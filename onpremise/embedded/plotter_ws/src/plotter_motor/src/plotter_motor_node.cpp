#include <chrono>
#include <memory>
#include <stdexcept>
#include <string>

#include "geometry_msgs/msg/point.hpp"
#include "geometry_msgs/msg/point_stamped.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/string.hpp"
#include "std_msgs/msg/u_int8.hpp"
#include "std_srvs/srv/trigger.hpp"
#include "yaml-cpp/yaml.h"

#include "plotter_motor/corexy_controller.hpp"
#include "plotter_motor/esp_serial_client.hpp"
#include "plotter_motor/esp_serial_motor.hpp"

using namespace plotter_motor;
using namespace std::chrono_literals;

// XY 전용 노드. Z축 제어는 별도 노드(z_servo_node 등)에서 담당.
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

    // motion.default_speed는 형식상 선언만 한다.
    // 실제 모터에 전달되는 속도는 HARD_SPEED_RPM(corexy_controller.hpp)으로 고정.
    // 이 값이 다른 채로 들어오면 init 단계에서 warn 로그 후 덮어쓴다.
    declare_parameter<int>("motion.default_speed", HARD_SPEED_RPM);
    declare_parameter<int>("motion.default_accel", 2);

    declare_parameter<std::string>(
      "sections_config_path",
      "/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/plotter_section/config/sections.yaml");

    declare_parameter<double>("state_pub_period_sec", 0.05);

    // ===== 파라미터 로드 =====
    bool dry = get_parameter("dry_run").as_bool();
    load_shelf_from_sections_yaml(
      get_parameter("sections_config_path").as_string());

    if (dry) {
      RCLCPP_WARN(get_logger(),
        "DRY-RUN mode: no serial commands sent to ESP32. "
        "cmd_xy / set_home / stop will only log.");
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
      // 속도 silent override (3중 방어 中 노드 레이어).
      // yaml/launch에서 들어온 값이 HARD_SPEED_RPM과 다르면 무시 + warn 로그.
      // 어차피 CoreXYController 생성자에서도 한 번 더 clamp한다.
      int requested_speed = static_cast<int>(
        get_parameter("motion.default_speed").as_int());
      if (requested_speed != HARD_SPEED_RPM) {
        RCLCPP_WARN(get_logger(),
          "motion.default_speed=%d 요청을 무시하고 HARD_SPEED_RPM=%u로 고정",
          requested_speed, HARD_SPEED_RPM);
      }
      cfg.default_speed = HARD_SPEED_RPM;
      cfg.default_accel = static_cast<uint8_t>(
        get_parameter("motion.default_accel").as_int());

      corexy_ = std::make_unique<CoreXYController>(
        motor_a_.get(), motor_b_.get(), cfg, get_logger());

      // 부팅 직후 활성화
      if (!corexy_->enable_all()) {
        RCLCPP_WARN(get_logger(), "enable_all failed at startup");
      }
    }

    // ===== ROS 인터페이스 =====
    cmd_xy_sub_ = create_subscription<geometry_msgs::msg::Point>(
      "/plotter/cmd_xy", 10,
      std::bind(&PlotterMotorNode::on_cmd_xy, this, std::placeholders::_1));

    set_home_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/set_home",
      std::bind(&PlotterMotorNode::on_set_home, this,
                std::placeholders::_1, std::placeholders::_2));

    stop_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/stop",
      std::bind(&PlotterMotorNode::on_stop, this,
                std::placeholders::_1, std::placeholders::_2));

    state_pub_ = create_publisher<geometry_msgs::msg::PointStamped>(
      "/plotter/state", 10);

    // ===== Z 포워딩 (z_servo_node 와 시리얼 단독 점유 공유) =====
    // 단일 ESP32 가정 — XY 와 Z 가 같은 펌웨어 / 같은 시리얼 포트.
    // z_servo_node 는 EspSerialClient 직접 접근 불가 (시리얼 mutex 점유 충돌)
    // → ROS topic 으로 z 명령 받아 시리얼 송신, z 응답 라인을 ROS topic 으로 발행.
    z_resp_raw_pub_ = create_publisher<std_msgs::msg::String>(
      "/plotter/z_resp_raw", 50);
    z_cmd_raw_sub_ = create_subscription<std_msgs::msg::String>(
      "/plotter/z_cmd_raw", 50,
      std::bind(&PlotterMotorNode::on_z_cmd_raw, this, std::placeholders::_1));

    // dry_run=false 일 때만 실제 시리얼로 Z 라인 라우팅 등록.
    if (!dry && client_) {
      client_->set_z_line_callback([this](const std::string & line) {
        std_msgs::msg::String msg;
        msg.data = line;
        z_resp_raw_pub_->publish(msg);
      });

      // XY 리미트 이벤트 콜백 — 펌웨어 ISR push 를 받아 cached state 갱신.
      client_->set_limit_line_callback([this](const std::string & line) {
        on_limit_line(line);
      });

      // 부팅 시 펌웨어가 이미 트리거 상태인지 즉시 조회 (sanity).
      // 펌웨어 부팅 sanity check 실패 시 ERR LIMIT_WIRING 가 자동 push 됨.
      client_->send_no_reply("LIMITS_INFO");
    }

    // /plotter/limits — XY 리미트 스위치 현재 PRESSED 상태 (bit0=X-, bit1=Y-).
    limits_pub_ = create_publisher<std_msgs::msg::UInt8>("/plotter/limits", 10);

    double period = get_parameter("state_pub_period_sec").as_double();
    auto period_ms = std::chrono::milliseconds(static_cast<int>(period * 1000));
    state_timer_ = create_wall_timer(
      period_ms, std::bind(&PlotterMotorNode::publish_state, this));

    RCLCPP_INFO(get_logger(),
      "plotter_motor_node ready (XY only, shelf=%.1fx%.1f mm, dry_run=%s)",
      shelf_w_, shelf_h_, dry ? "true" : "false");
  }

  // Z 명령 raw 문자열을 그대로 시리얼로 forward. 응답은 reader thread 가
  // z_line_callback 으로 받아 /plotter/z_resp_raw 에 발행.
  void on_z_cmd_raw(const std_msgs::msg::String::SharedPtr msg)
  {
    if (!client_) {
      RCLCPP_DEBUG(get_logger(), "z_cmd_raw '%s' dropped (dry_run)",
                   msg->data.c_str());
      return;
    }
    if (!client_->send_no_reply(msg->data)) {
      RCLCPP_WARN(get_logger(), "z_cmd_raw '%s' serial write failed",
                  msg->data.c_str());
    }
  }

  ~PlotterMotorNode() override
  {
    if (corexy_) {
      corexy_->stop_all();
      corexy_->disable_all();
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
    // 1차 가드: 소프트 shelf 범위 (430×620 mm)
    if (msg->x < 0 || msg->x > shelf_w_ || msg->y < 0 || msg->y > shelf_h_) {
      RCLCPP_WARN(get_logger(),
        "cmd_xy (%.2f, %.2f) outside shelf [0..%.1f, 0..%.1f]",
        msg->x, msg->y, shelf_w_, shelf_h_);
      return;
    }

    // 2차 가드: 물리 X-/Y- 리미트 스위치 방향 게이팅.
    //   limit PRESSED 상태에서는 그 방향 음수 성분 명령만 차단,
    //   나머지 방향(평행 / 양수 성분 포함)은 모두 허용.
    //   last_x_/last_y_ 는 encoder readback 으로 갱신되는 현재 실제 위치.
    double dx = msg->x - last_x_;
    double dy = msg->y - last_y_;
    if (x_limit_pressed_ && dx < 0.0) {
      RCLCPP_WARN(get_logger(),
        "cmd_xy (%.2f, %.2f) rejected: X- limit PRESSED blocks -X (dx=%.2f)",
        msg->x, msg->y, dx);
      return;
    }
    if (y_limit_pressed_ && dy < 0.0) {
      RCLCPP_WARN(get_logger(),
        "cmd_xy (%.2f, %.2f) rejected: Y- limit PRESSED blocks -Y (dy=%.2f)",
        msg->x, msg->y, dy);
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

  // 펌웨어가 비동기로 push 하는 limit 이벤트 라인 처리.
  //   "EVT LIMIT_HIT axis=X-"   : ISR rising edge → 양 모터 정지는 펌웨어 책임,
  //                              ROS 는 state 갱신 + 경고 로그만.
  //   "EVT LIMIT_CLEAR axis=X-" : ISR falling edge → state 갱신.
  //   "OK LIMITS x=0 y=0"       : LIMITS_INFO 쿼리 응답 (부팅 직후 1회).
  //   "ERR LIMIT_WIRING x=1 y=0": 부팅 sanity check 실패 (단선/미연결 의심).
  void on_limit_line(const std::string & line)
  {
    if (line.rfind("EVT LIMIT_HIT", 0) == 0) {
      bool is_x = line.find("axis=X") != std::string::npos;
      bool is_y = line.find("axis=Y") != std::string::npos;
      if (is_x) x_limit_pressed_ = true;
      if (is_y) y_limit_pressed_ = true;
      RCLCPP_ERROR(get_logger(),
        "LIMIT HIT %s%s — both motors stopped by firmware ISR",
        is_x ? "X-" : "", is_y ? "Y-" : "");
      publish_limits();
    } else if (line.rfind("EVT LIMIT_CLEAR", 0) == 0) {
      bool is_x = line.find("axis=X") != std::string::npos;
      bool is_y = line.find("axis=Y") != std::string::npos;
      if (is_x) x_limit_pressed_ = false;
      if (is_y) y_limit_pressed_ = false;
      RCLCPP_INFO(get_logger(), "LIMIT CLEAR %s%s",
                  is_x ? "X-" : "", is_y ? "Y-" : "");
      publish_limits();
    } else if (line.rfind("OK LIMITS", 0) == 0) {
      // "OK LIMITS x=<0|1> y=<0|1>"
      x_limit_pressed_ = (line.find("x=1") != std::string::npos);
      y_limit_pressed_ = (line.find("y=1") != std::string::npos);
      RCLCPP_INFO(get_logger(),
        "LIMITS_INFO: x=%d y=%d",
        x_limit_pressed_ ? 1 : 0, y_limit_pressed_ ? 1 : 0);
      publish_limits();
    } else if (line.rfind("ERR LIMIT_WIRING", 0) == 0) {
      // 부팅 sanity 실패 — 단선/미연결/잘못된 NC 의심.
      RCLCPP_FATAL(get_logger(),
        "LIMIT WIRING FAULT: %s — motors stay disabled until resolved",
        line.c_str());
      x_limit_pressed_ = true;
      y_limit_pressed_ = true;  // safe default: 양쪽 다 PRESSED 로 간주 → 모든 cmd 거부
      publish_limits();
    } else {
      RCLCPP_WARN(get_logger(), "unknown LIMIT line: %s", line.c_str());
    }
  }

  void publish_limits()
  {
    std_msgs::msg::UInt8 msg;
    msg.data = static_cast<uint8_t>(
      (x_limit_pressed_ ? 0x01 : 0x00) |
      (y_limit_pressed_ ? 0x02 : 0x00));
    limits_pub_->publish(msg);
  }

  // mqtt_api.md §5-9 set_home: 현재 위치를 (0,0)으로 영점 선언 (모터 미동작).
  // 펌웨어 HOME <id> 명령은 이름과 달리 "현재 인코더 카운트를 0으로" 선언만 함.
  void on_set_home(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = true;
    if (corexy_) {
      ok = corexy_->home_xy();
    } else {
      RCLCPP_INFO(get_logger(), "[DRYRUN] set_home");
    }
    last_x_ = 0.0;
    last_y_ = 0.0;
    res->success = ok;
    res->message = ok ? "home reset (0,0)" : "set_home failed";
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
    res->success = ok;
    res->message = ok ? "stopped (XY only)" : "stop failed";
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
    st.point.z = 0.0;  // Z는 별도 노드에서 관리. 이 노드는 항상 0 발행.
    state_pub_->publish(st);
  }

  double shelf_w_{0.0};
  double shelf_h_{0.0};
  double last_x_{0.0};
  double last_y_{0.0};

  // XY 리미트 스위치 cached level 상태 (펌웨어 EVT push 로 갱신).
  bool x_limit_pressed_{false};
  bool y_limit_pressed_{false};

  std::unique_ptr<EspSerialClient> client_;
  std::unique_ptr<EspSerialMotor> motor_a_;
  std::unique_ptr<EspSerialMotor> motor_b_;
  std::unique_ptr<CoreXYController> corexy_;

  rclcpp::Subscription<geometry_msgs::msg::Point>::SharedPtr cmd_xy_sub_;
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr z_cmd_raw_sub_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr z_resp_raw_pub_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr set_home_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr stop_srv_;
  rclcpp::Publisher<geometry_msgs::msg::PointStamped>::SharedPtr state_pub_;
  rclcpp::Publisher<std_msgs::msg::UInt8>::SharedPtr limits_pub_;
  rclcpp::TimerBase::SharedPtr state_timer_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PlotterMotorNode>());
  rclcpp::shutdown();
  return 0;
}
