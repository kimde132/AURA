#include <chrono>
#include <memory>
#include <stdexcept>
#include <string>

#include "geometry_msgs/msg/point.hpp"
#include "geometry_msgs/msg/point_stamped.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/float64.hpp"
#include "std_srvs/srv/trigger.hpp"
#include "yaml-cpp/yaml.h"

#include "plotter_motor/corexy_controller.hpp"
#include "plotter_motor/esp_serial_client.hpp"
#include "plotter_motor/esp_serial_motor.hpp"
#include "plotter_motor/esp_serial_zservo.hpp"

using namespace plotter_motor;
using namespace std::chrono_literals;

class PlotterMotorNode : public rclcpp::Node
{
public:
  PlotterMotorNode()
  : Node("plotter_motor_node")
  {
    // ===== 파라미터 선언 =====
    declare_parameter<bool>("dry_run", true);

    declare_parameter<std::string>("esp_serial.device", "/dev/ttyUSB0");
    declare_parameter<int>("esp_serial.baudrate", 115200);

    declare_parameter<int>("corexy.motor_a_id", 1);
    declare_parameter<int>("corexy.motor_b_id", 2);
    declare_parameter<int>("corexy.sign_x_a", 1);
    declare_parameter<int>("corexy.sign_y_a", 1);
    declare_parameter<int>("corexy.sign_x_b", 1);
    declare_parameter<int>("corexy.sign_y_b", -1);

    declare_parameter<double>("mechanical.mm_per_rev", 40.0);
    declare_parameter<int>("mechanical.steps_per_rev", 3200);
    declare_parameter<int>("mechanical.encoder_per_rev", 16384);

    declare_parameter<int>("motion.default_speed", 320);
    declare_parameter<int>("motion.default_accel", 2);

    declare_parameter<std::string>(
      "sections_config_path",
      "/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/plotter_section/config/sections.yaml");

    declare_parameter<double>("state_pub_period_sec", 0.5);

    declare_parameter<bool>("z_servo.enabled", true);
    declare_parameter<double>("z_servo.rate_mm_per_s", 4.0);
    declare_parameter<double>("z_servo.travel_max_mm", 80.0);
    declare_parameter<bool>("z_servo.shelf_off_on_start", false);

    // ===== 파라미터 로드 =====
    bool dry = get_parameter("dry_run").as_bool();
    load_shelf_from_sections_yaml(
      get_parameter("sections_config_path").as_string());
    z_enabled_ = get_parameter("z_servo.enabled").as_bool();
    z_rate_mm_per_s_ = get_parameter("z_servo.rate_mm_per_s").as_double();
    z_travel_max_mm_ = get_parameter("z_servo.travel_max_mm").as_double();

    if (dry) {
      RCLCPP_WARN(get_logger(),
        "DRY-RUN mode: no serial commands sent to ESP32. "
        "cmd_xy / home / stop will only log.");
    } else {
      std::string device = get_parameter("esp_serial.device").as_string();
      int baud = get_parameter("esp_serial.baudrate").as_int();

      client_ = std::make_unique<EspSerialClient>(get_logger());
      if (!client_->open(device, baud)) {
        throw std::runtime_error("EspSerialClient.open failed");
      }

      int motor_a_id = get_parameter("corexy.motor_a_id").as_int();
      int motor_b_id = get_parameter("corexy.motor_b_id").as_int();

      motor_a_ = std::make_unique<EspSerialMotor>(motor_a_id, client_.get(),
                                                  get_logger());
      motor_b_ = std::make_unique<EspSerialMotor>(motor_b_id, client_.get(),
                                                  get_logger());

      CoreXYConfig cfg;
      cfg.sign_x_a = static_cast<int>(get_parameter("corexy.sign_x_a").as_int());
      cfg.sign_y_a = static_cast<int>(get_parameter("corexy.sign_y_a").as_int());
      cfg.sign_x_b = static_cast<int>(get_parameter("corexy.sign_x_b").as_int());
      cfg.sign_y_b = static_cast<int>(get_parameter("corexy.sign_y_b").as_int());
      cfg.mm_per_rev = get_parameter("mechanical.mm_per_rev").as_double();
      cfg.steps_per_rev = static_cast<uint32_t>(
        get_parameter("mechanical.steps_per_rev").as_int());
      cfg.encoder_per_rev = static_cast<uint32_t>(
        get_parameter("mechanical.encoder_per_rev").as_int());
      cfg.default_speed = static_cast<uint16_t>(
        get_parameter("motion.default_speed").as_int());
      cfg.default_accel = static_cast<uint8_t>(
        get_parameter("motion.default_accel").as_int());

      corexy_ = std::make_unique<CoreXYController>(
        motor_a_.get(), motor_b_.get(), cfg, get_logger());

      // 부팅 직후 활성화
      if (!corexy_->enable_all()) {
        RCLCPP_WARN(get_logger(), "enable_all failed at startup");
      }

      // Z 서보 (펌웨어가 motor_servo_bridge면 사용 가능)
      if (z_enabled_) {
        z_servo_ = std::make_unique<EspSerialZServo>(client_.get(),
                                                     get_logger());
        if (!z_servo_->attach()) {
          RCLCPP_WARN(get_logger(),
            "Z_ATTACH failed — Z 명령은 실패할 수 있음 (펌웨어 확인)");
        }
        if (!z_servo_->set_rate(z_rate_mm_per_s_)) {
          RCLCPP_WARN(get_logger(),
            "Z_SET_RATE %.3f failed at startup", z_rate_mm_per_s_);
        }
        if (get_parameter("z_servo.shelf_off_on_start").as_bool()) {
          z_servo_->shelf_off();
        }
      }
    }

    // ===== ROS 인터페이스 =====
    cmd_xy_sub_ = create_subscription<geometry_msgs::msg::Point>(
      "/plotter/cmd_xy", 10,
      std::bind(&PlotterMotorNode::on_cmd_xy, this, std::placeholders::_1));

    // Z는 signed delta mm. +가 카메라 빠지는 방향(선반에서 멀어짐).
    cmd_z_sub_ = create_subscription<std_msgs::msg::Float64>(
      "/plotter/cmd_z", 10,
      std::bind(&PlotterMotorNode::on_cmd_z, this, std::placeholders::_1));

    home_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/home",
      std::bind(&PlotterMotorNode::on_home, this,
                std::placeholders::_1, std::placeholders::_2));

    stop_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/stop",
      std::bind(&PlotterMotorNode::on_stop, this,
                std::placeholders::_1, std::placeholders::_2));

    z_home_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/z_home",
      std::bind(&PlotterMotorNode::on_z_home, this,
                std::placeholders::_1, std::placeholders::_2));

    z_stop_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/z_stop",
      std::bind(&PlotterMotorNode::on_z_stop, this,
                std::placeholders::_1, std::placeholders::_2));

    state_pub_ = create_publisher<geometry_msgs::msg::PointStamped>(
      "/plotter/state", 10);

    double period = get_parameter("state_pub_period_sec").as_double();
    auto period_ms = std::chrono::milliseconds(static_cast<int>(period * 1000));
    state_timer_ = create_wall_timer(
      period_ms, std::bind(&PlotterMotorNode::publish_state, this));

    RCLCPP_INFO(get_logger(),
      "plotter_motor_node ready (shelf=%.1fx%.1f mm, z_max=%.1f mm, "
      "z_rate=%.2f mm/s, dry_run=%s, z_enabled=%s)",
      shelf_w_, shelf_h_, z_travel_max_mm_, z_rate_mm_per_s_,
      dry ? "true" : "false", z_enabled_ ? "true" : "false");
  }

  ~PlotterMotorNode() override
  {
    if (corexy_) {
      corexy_->stop_all();
      corexy_->disable_all();
    }
    if (z_servo_) {
      z_servo_->stop();
    }
  }

private:
  // sections.yaml에서 shelf.width / shelf.height를 직접 읽음.
  // plotter_section_node가 같은 파일을 단일 소스로 관리.
  void load_shelf_from_sections_yaml(const std::string & path)
  {
    try {
      YAML::Node root = YAML::LoadFile(path);
      if (!root["shelf"]) {
        throw std::runtime_error("missing 'shelf' key in " + path);
      }
      shelf_w_ = root["shelf"]["width"].as<double>();
      shelf_h_ = root["shelf"]["height"].as<double>();
    } catch (const std::exception & e) {
      RCLCPP_ERROR(
        get_logger(),
        "failed to load shelf from %s: %s",
        path.c_str(), e.what());
      throw;
    }
  }

  void on_cmd_xy(const geometry_msgs::msg::Point::SharedPtr msg)
  {
    if (msg->x < 0 || msg->x > shelf_w_ || msg->y < 0 || msg->y > shelf_h_) {
      RCLCPP_WARN(get_logger(),
        "cmd_xy (%.2f, %.2f) outside shelf [0..%.1f, 0..%.1f]",
        msg->x, msg->y, shelf_w_, shelf_h_);
      return;
    }
    if (corexy_) {
      corexy_->move_to_xy_mm(msg->x, msg->y);
    } else {
      RCLCPP_INFO(get_logger(), "[DRYRUN] cmd_xy (%.2f, %.2f)",
                  msg->x, msg->y);
    }
    last_x_ = msg->x;
    last_y_ = msg->y;
  }

  void on_home(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = true;
    if (corexy_) {
      ok = corexy_->home_xy();
    } else {
      RCLCPP_INFO(get_logger(), "[DRYRUN] home_xy");
    }
    last_x_ = 0.0;
    last_y_ = 0.0;
    res->success = ok;
    res->message = ok ? "homed" : "home failed";
  }

  void on_stop(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = true;
    if (corexy_) {
      ok = corexy_->stop_all();
    } else {
      RCLCPP_INFO(get_logger(), "[DRYRUN] stop_all");
    }
    // Z도 함께 정지 (안전)
    if (z_servo_) {
      z_servo_->stop();
    }
    res->success = ok;
    res->message = ok ? "stopped" : "stop failed";
  }

  void on_cmd_z(const std_msgs::msg::Float64::SharedPtr msg)
  {
    double delta = msg->data;
    // 안전 한계 가드: z_est + delta가 [0, travel_max] 안에 있어야 함
    double target = z_est_mm_ + delta;
    if (target < 0.0 || target > z_travel_max_mm_) {
      RCLCPP_WARN(get_logger(),
        "cmd_z delta=%.2f rejected: target %.2f out of [0..%.1f] mm",
        delta, target, z_travel_max_mm_);
      return;
    }
    if (z_servo_) {
      if (z_servo_->move_mm(delta)) {
        // 펌웨어가 distance/rate ms 동안 움직이고 자동 정지.
        // 추정 위치는 즉시 갱신 (호출 측 폴링이 펌웨어 진행을 안 기다림).
        z_est_mm_ = target;
        RCLCPP_INFO(get_logger(),
          "cmd_z delta=%+.2f -> z_est=%.2f mm", delta, z_est_mm_);
      }
    } else {
      RCLCPP_INFO(get_logger(),
        "[DRYRUN/Z-disabled] cmd_z delta=%+.2f (would target %.2f)",
        delta, target);
      z_est_mm_ = target;
    }
  }

  void on_z_home(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = true;
    if (z_servo_) {
      ok = z_servo_->home();
    } else {
      RCLCPP_INFO(get_logger(), "[DRYRUN/Z-disabled] z_home");
    }
    z_est_mm_ = 0.0;
    res->success = ok;
    res->message = ok ? "z homed (z_est=0)" : "z_home failed";
  }

  void on_z_stop(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = true;
    if (z_servo_) {
      ok = z_servo_->stop();
    } else {
      RCLCPP_INFO(get_logger(), "[DRYRUN/Z-disabled] z_stop");
    }
    res->success = ok;
    res->message = ok ? "z stopped" : "z_stop failed";
  }

  void publish_state()
  {
    geometry_msgs::msg::PointStamped st;
    st.header.stamp = now();
    st.header.frame_id = "shelf";

    if (corexy_) {
      double x = 0.0, y = 0.0;
      if (corexy_->read_xy_mm(x, y)) {
        last_x_ = x;
        last_y_ = y;
      }
    }
    st.point.x = last_x_;
    st.point.y = last_y_;
    st.point.z = z_est_mm_;  // 시간 적분 추정값 (인코더 없음)
    state_pub_->publish(st);
  }

  double shelf_w_{0.0};
  double shelf_h_{0.0};
  double last_x_{0.0};
  double last_y_{0.0};

  // Z축 (펌웨어가 시간 적분으로 위치 추정 → 노드도 동기 캐시 유지)
  bool z_enabled_{true};
  double z_rate_mm_per_s_{4.0};
  double z_travel_max_mm_{80.0};
  double z_est_mm_{0.0};

  std::unique_ptr<EspSerialClient> client_;
  std::unique_ptr<EspSerialMotor> motor_a_;
  std::unique_ptr<EspSerialMotor> motor_b_;
  std::unique_ptr<CoreXYController> corexy_;
  std::unique_ptr<EspSerialZServo> z_servo_;

  rclcpp::Subscription<geometry_msgs::msg::Point>::SharedPtr cmd_xy_sub_;
  rclcpp::Subscription<std_msgs::msg::Float64>::SharedPtr cmd_z_sub_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr home_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr stop_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr z_home_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr z_stop_srv_;
  rclcpp::Publisher<geometry_msgs::msg::PointStamped>::SharedPtr state_pub_;
  rclcpp::TimerBase::SharedPtr state_timer_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PlotterMotorNode>());
  rclcpp::shutdown();
  return 0;
}
