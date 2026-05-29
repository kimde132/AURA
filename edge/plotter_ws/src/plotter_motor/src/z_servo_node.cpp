// Z 서보 MQTT ↔ /plotter/z_cmd_raw 브리지 노드.
// 명세: docs/mqtt_z_api.md
// 시리얼 layer 는 plotter_motor_node 의 EspSerialClient 단독 점유 — 본 노드는
// /plotter/z_cmd_raw / /plotter/z_resp_raw ROS topic 으로만 통신.

#include "plotter_motor/z_servo_node.hpp"

#include <chrono>
#include <cstring>
#include <sstream>
#include <unistd.h>   // getpid

namespace plotter_motor
{

using namespace std::chrono_literals;
using json = nlohmann::json;

static inline std::chrono::steady_clock::duration to_steady(double seconds)
{
  return std::chrono::duration_cast<std::chrono::steady_clock::duration>(
    std::chrono::duration<double>(seconds));
}

// ─────────────────────────────────────────────────────────────────
//  생성자 / 소멸자
// ─────────────────────────────────────────────────────────────────

ZServoNode::ZServoNode()
: rclcpp::Node("z_servo_node")
{
  boot_settle_s_                  = declare_parameter<double>("boot_settle_s", 7.0);
  rate_mm_per_s_                  = declare_parameter<double>("rate_mm_per_s", 28.85);
  z_home_timeout_s_               = declare_parameter<double>("z_home_timeout_s", 8.0);
  move_timeout_margin_s_          = declare_parameter<double>("move_timeout_margin_s", 1.0);
  mqtt_broker_                    = declare_parameter<std::string>("mqtt_broker", "your-domain.example.com");
  mqtt_port_                      = declare_parameter<int>("mqtt_port", 1883);
  mqtt_username_                  = declare_parameter<std::string>("mqtt_username", "s302");
  mqtt_password_                  = declare_parameter<std::string>("mqtt_password", "1");
  mqtt_client_id_                 = declare_parameter<std::string>("mqtt_client_id", "plotter_zservo");
  mqtt_cmd_topic_                 = declare_parameter<std::string>("mqtt_cmd_topic", "plotter/cmd");
  mqtt_res_topic_                 = declare_parameter<std::string>("mqtt_res_topic", "plotter/res");
  mqtt_keepalive_s_               = declare_parameter<int>("mqtt_keepalive_s", 30);

  RCLCPP_INFO(get_logger(), "z_servo_node starting (mqtt=%s:%d)",
              mqtt_broker_.c_str(), mqtt_port_);

  // ROS pub/sub — 시리얼은 plotter_motor_node 가 점유, 본 노드는 forward 만.
  z_cmd_raw_pub_ = create_publisher<std_msgs::msg::String>(
    "/plotter/z_cmd_raw", 50);
  z_resp_raw_sub_ = create_subscription<std_msgs::msg::String>(
    "/plotter/z_resp_raw", 50,
    std::bind(&ZServoNode::on_z_resp_raw, this, std::placeholders::_1));

  // MQTT 연결 즉시 — plotter_motor_node 의 시리얼 부팅 통과 대기는 별도 timer.
  start_mqtt();

  schedule_boot_sequence();

  tick_timer_ = create_wall_timer(100ms, [this] { tick(); });
}

ZServoNode::~ZServoNode()
{
  stop_mqtt();
}

// ─────────────────────────────────────────────────────────────────
//  부팅 시퀀스 (one-shot timer)
// ─────────────────────────────────────────────────────────────────

void ZServoNode::schedule_boot_sequence()
{
  // 펌웨어 자동 호밍이 ~7초 걸림. plotter_motor_node 시리얼 open 후 그 시간 + 마진
  // 만큼 대기한 뒤 Z_SET_RATE + Z_HOME forward.
  boot_timer_ = create_wall_timer(
    std::chrono::milliseconds(static_cast<int>(boot_settle_s_ * 1000)),
    [this]() {
      send_boot_setrate();
      send_boot_z_home();
      boot_timer_->cancel();  // one-shot
    });
}

void ZServoNode::send_boot_setrate()
{
  std::ostringstream cmd;
  cmd << "Z_SET_RATE " << rate_mm_per_s_;
  forward_serial(cmd.str());
}

void ZServoNode::send_boot_z_home()
{
  std::lock_guard<std::mutex> lock(state_mutex_);
  Pending p;
  p.action   = "z_home";
  p.t_id     = "";
  p.deadline = std::chrono::steady_clock::now() + to_steady(z_home_timeout_s_);
  pending_   = p;
  forward_serial("Z_HOME");
  RCLCPP_INFO(get_logger(), "boot Z_HOME forwarded (waiting OK Z_HOME...)");
}

void ZServoNode::forward_serial(const std::string & line)
{
  std_msgs::msg::String msg;
  msg.data = line;
  z_cmd_raw_pub_->publish(msg);
}

// ─────────────────────────────────────────────────────────────────
//  시리얼 응답 라인 (ROS topic)
// ─────────────────────────────────────────────────────────────────

void ZServoNode::on_z_resp_raw(const std_msgs::msg::String::SharedPtr msg)
{
  const std::string & line = msg->data;
  if (line.rfind("OK Z_MOVE", 0) == 0) {
    on_ok_move(line);
  } else if (line.rfind("OK Z_HOME", 0) == 0) {
    on_ok_home(line);
  } else if (line.rfind("OK Z_STOP", 0) == 0) {
    // stop 자체 응답은 XY 측 책임 (명세 §5-6) → 흡수.
    RCLCPP_DEBUG(get_logger(), "[esp absorb] %s", line.c_str());
  } else if (line.rfind("ERR_Z", 0) == 0) {
    on_err_z(line);
  } else {
    // INFO Z_MOVE_START / INFO Z_HOME_START / OK Z_SET_RATE 등.
    RCLCPP_INFO(get_logger(), "[esp] %s", line.c_str());
  }
}

// ─────────────────────────────────────────────────────────────────
//  MQTT
// ─────────────────────────────────────────────────────────────────

void ZServoNode::start_mqtt()
{
  mosquitto_lib_init();
  // client_id 에 pid 추가하여 stale connection 충돌 회피.
  // 같은 client_id 두 connection 동시 접속 시 broker 가 한쪽 끊으므로,
  // 노드 재시작 직후 broker 가 이전 connection stale 로 인식하면 새 연결 실패.
  std::string cid = mqtt_client_id_ + "_" + std::to_string(getpid());
  mosq_ = mosquitto_new(cid.c_str(), true, this);
  if (!mosq_) {
    RCLCPP_FATAL(get_logger(), "mosquitto_new failed");
    throw std::runtime_error("mosquitto_new failed");
  }
  mosquitto_connect_callback_set(mosq_, &ZServoNode::mqtt_on_connect_static);
  mosquitto_message_callback_set(mosq_, &ZServoNode::mqtt_on_message_static);

  if (!mqtt_username_.empty()) {
    int auth_rc = mosquitto_username_pw_set(
      mosq_, mqtt_username_.c_str(),
      mqtt_password_.empty() ? nullptr : mqtt_password_.c_str());
    if (auth_rc != MOSQ_ERR_SUCCESS) {
      RCLCPP_ERROR(get_logger(), "mosquitto_username_pw_set failed: %s",
                   mosquitto_strerror(auth_rc));
    } else {
      RCLCPP_INFO(get_logger(), "mqtt auth set (user=%s)", mqtt_username_.c_str());
    }
  }

  int rc = mosquitto_connect(mosq_, mqtt_broker_.c_str(), mqtt_port_, mqtt_keepalive_s_);
  if (rc != MOSQ_ERR_SUCCESS) {
    RCLCPP_ERROR(get_logger(), "mosquitto_connect failed: %s", mosquitto_strerror(rc));
  }
  mosquitto_loop_start(mosq_);
}

void ZServoNode::stop_mqtt()
{
  if (mosq_) {
    mosquitto_loop_stop(mosq_, true);
    mosquitto_disconnect(mosq_);
    mosquitto_destroy(mosq_);
    mosq_ = nullptr;
  }
  mosquitto_lib_cleanup();
}

void ZServoNode::mqtt_on_connect_static(struct mosquitto * m, void * obj, int rc)
{
  auto * self = static_cast<ZServoNode *>(obj);
  if (rc == 0) {
    RCLCPP_INFO(self->get_logger(), "mqtt connected, subscribing %s",
                self->mqtt_cmd_topic_.c_str());
    mosquitto_subscribe(m, nullptr, self->mqtt_cmd_topic_.c_str(), 1);
  } else {
    RCLCPP_WARN(self->get_logger(), "mqtt connect rc=%d", rc);
  }
}

void ZServoNode::mqtt_on_message_static(struct mosquitto *, void * obj,
                                        const struct mosquitto_message * msg)
{
  auto * self = static_cast<ZServoNode *>(obj);
  if (!msg || !msg->payload || msg->payloadlen <= 0) return;
  std::string payload(static_cast<const char *>(msg->payload),
                      static_cast<size_t>(msg->payloadlen));
  try { self->on_mqtt_message(payload); }
  catch (const std::exception & e) {
    RCLCPP_ERROR(self->get_logger(), "on_mqtt_message exception: %s", e.what());
  }
}

void ZServoNode::on_mqtt_message(const std::string & payload)
{
  json j;
  try { j = json::parse(payload); }
  catch (const std::exception & e) {
    RCLCPP_WARN(get_logger(), "mqtt payload not JSON: %s", e.what());
    return;
  }
  std::string action = j.value("action", "");
  RCLCPP_INFO(get_logger(), "mqtt cmd action=%s", action.c_str());
  if (action == "move_z")            handle_move_z(j);
  else if (action == "z_home")        handle_z_home(j);
  else if (action == "stop")          handle_stop(j);
  // get_position 은 XY 전용 액션 (docs/api/mqtt/protocol.md §9-7) — 라우터가 단독 응답.
  // 본 노드는 처리하지 않음.
}

// ─────────────────────────────────────────────────────────────────
//  MQTT 액션 핸들러
// ─────────────────────────────────────────────────────────────────

void ZServoNode::handle_move_z(const json & cmd)
{
  std::string t_id = cmd.value("T_ID", "");
  json param = cmd.value("param", json::object());
  std::string dir = param.value("dir", "");
  double dist = param.value("dist", 0.0);

  if (dir != "+z" && dir != "-z") {
    publish_response({{"T_ID", t_id}, {"dir", dir}, {"dist", dist},
                      {"bool", false}, {"error", "dist must be positive"}});
    return;
  }
  if (dist <= 0.0) {
    publish_response({{"T_ID", t_id}, {"dir", dir}, {"dist", dist},
                      {"bool", false}, {"error", "dist must be positive"}});
    return;
  }

  std::lock_guard<std::mutex> lock(state_mutex_);

  if (!ready_) {
    publish_response({{"T_ID", t_id}, {"dir", dir}, {"dist", dist},
                      {"bool", false}, {"error", "z servo not ready"}});
    return;
  }
  if (pending_.has_value()) {
    publish_response({{"T_ID", t_id}, {"dir", dir}, {"dist", dist},
                      {"bool", false}, {"error", "z busy"}});
    return;
  }

  double signed_mm = (dir == "+z") ? dist : -dist;
  double timeout_s = dist / rate_mm_per_s_ + move_timeout_margin_s_;

  Pending p;
  p.action = "move_z"; p.t_id = t_id; p.dir = dir; p.dist = dist;
  p.deadline = std::chrono::steady_clock::now() + to_steady(timeout_s);
  pending_ = p;

  char buf[48];
  std::snprintf(buf, sizeof(buf), "Z_MOVE %+.3f", signed_mm);
  forward_serial(buf);
}

void ZServoNode::handle_z_home(const json & cmd)
{
  std::string t_id = cmd.value("T_ID", "");
  std::lock_guard<std::mutex> lock(state_mutex_);

  if (pending_.has_value()) {
    publish_response({{"T_ID", t_id}, {"bool", false}, {"error", "z busy"}});
    return;
  }

  Pending p;
  p.action = "z_home"; p.t_id = t_id;
  p.deadline = std::chrono::steady_clock::now() + to_steady(z_home_timeout_s_);
  pending_ = p;
  forward_serial("Z_HOME");
}

void ZServoNode::handle_stop(const json & /*cmd*/)
{
  std::lock_guard<std::mutex> lock(state_mutex_);

  if (pending_.has_value() && !pending_->t_id.empty()) {
    publish_response(failure_payload_from_pending(*pending_, "stopped"));
  }
  pending_.reset();

  forward_serial("Z_STOP");
  // stop 자체 응답은 XY 측 책임 (명세 §5-6) — 발송하지 않음.
}

// ─────────────────────────────────────────────────────────────────
//  시리얼 응답 → MQTT 응답
// ─────────────────────────────────────────────────────────────────

void ZServoNode::on_ok_move(const std::string & /*line*/)
{
  std::lock_guard<std::mutex> lock(state_mutex_);
  if (!pending_.has_value() || pending_->action != "move_z") {
    RCLCPP_DEBUG(get_logger(), "stray OK Z_MOVE");
    return;
  }
  Pending p = *pending_;
  pending_.reset();
  if (!p.t_id.empty()) {
    publish_response({{"T_ID", p.t_id}, {"dir", p.dir},
                      {"dist", p.dist}, {"bool", true}});
  }
}

void ZServoNode::on_ok_home(const std::string & /*line*/)
{
  std::lock_guard<std::mutex> lock(state_mutex_);
  // pending 무관하게 OK Z_HOME 받으면 ready=true 마크. (펌웨어 자동 호밍 응답이
  // 우리 boot 명령보다 먼저 도착하는 케이스 + 명시 z_home 응답 둘 다 커버.)
  if (pending_.has_value() && pending_->action == "z_home") {
    Pending p = *pending_;
    pending_.reset();
    ready_ = true;
    if (!p.t_id.empty()) {
      publish_response({{"T_ID", p.t_id}, {"bool", true}});
    } else {
      RCLCPP_INFO(get_logger(), "boot Z_HOME complete, ready=true");
    }
  } else {
    // 펌웨어 자동 호밍 OK Z_HOME (auto) 가 boot timer 보다 먼저 온 경우.
    ready_ = true;
    RCLCPP_INFO(get_logger(), "esp auto Z_HOME observed, ready=true");
  }
}

void ZServoNode::on_err_z(const std::string & line)
{
  // "ERR_Z <reason>" 형식. prefix 떼서 reason 만 MQTT error 필드로.
  // line 길이가 "ERR_Z " (6자) 이상이면 그 뒤가 reason.
  std::string reason;
  if (line.size() > 6) reason = line.substr(6);
  else                 reason = line;

  std::lock_guard<std::mutex> lock(state_mutex_);
  if (!pending_.has_value()) {
    RCLCPP_DEBUG(get_logger(), "stray ERR_Z: %s", line.c_str());
    return;
  }

  // +z fault 시 펌웨어 ready=false 와 동기 (명세 §5-1)
  if (reason.find("limit triggered (unexpected)") != std::string::npos) {
    ready_ = false;
  }

  Pending p = *pending_;
  pending_.reset();
  if (!p.t_id.empty()) {
    publish_response(failure_payload_from_pending(p, reason));
  }
}

// ─────────────────────────────────────────────────────────────────
//  periodic
// ─────────────────────────────────────────────────────────────────

void ZServoNode::tick()
{
  std::lock_guard<std::mutex> lock(state_mutex_);
  if (!pending_.has_value()) return;
  if (std::chrono::steady_clock::now() < pending_->deadline) return;

  RCLCPP_WARN(get_logger(), "pending timeout action=%s", pending_->action.c_str());
  Pending p = *pending_;
  pending_.reset();
  if (!p.t_id.empty()) {
    publish_response(failure_payload_from_pending(p, "firmware timeout"));
  }
}

// ─────────────────────────────────────────────────────────────────
//  응답 helpers
// ─────────────────────────────────────────────────────────────────

json ZServoNode::failure_payload_from_pending(const Pending & p,
                                              const std::string & error) const
{
  json out = {{"T_ID", p.t_id}, {"bool", false}, {"error", error}};
  if (p.action == "move_z") {
    out["dir"]  = p.dir;
    out["dist"] = p.dist;
  }
  return out;
}

void ZServoNode::publish_response(const json & resp)
{
  if (!mosq_) {
    RCLCPP_WARN(get_logger(), "mqtt not ready, drop response: %s",
                resp.dump().c_str());
    return;
  }
  std::string payload = resp.dump();
  int rc = mosquitto_publish(mosq_, nullptr, mqtt_res_topic_.c_str(),
                             static_cast<int>(payload.size()),
                             payload.data(), 1, false);
  if (rc != MOSQ_ERR_SUCCESS) {
    RCLCPP_WARN(get_logger(), "mosquitto_publish rc=%s",
                mosquitto_strerror(rc));
  }
}

}  // namespace plotter_motor

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  auto node = std::make_shared<plotter_motor::ZServoNode>();
  rclcpp::spin(node);
  rclcpp::shutdown();
  return 0;
}
