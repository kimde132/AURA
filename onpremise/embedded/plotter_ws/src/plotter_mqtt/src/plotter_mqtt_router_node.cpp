/*
 * plotter_mqtt_router_node.cpp — MQTT JSON 명령을 ROS 인터페이스로 라우팅.
 *
 * 흐름:
 *   [Backend] --MQTT plotter/cmd--> [plotter_mqtt 브리지] --/mqtt_in--> [이 노드]
 *     이 노드: JSON 파싱 -> action 분기 -> ROS topic/service 호출
 *     응답 JSON -> /mqtt_out -> [plotter_mqtt 브리지] -> MQTT plotter/res
 *
 * 지원 액션 (Phase 3-A):
 *   - home          -> /plotter/home (Trigger)
 *   - stop          -> /plotter/stop (Trigger) + 가까운 섹션 응답
 *   - get_position  -> 캐시된 /plotter/state
 *   - goto_xy       -> 현재 위치 + dir·dist -> /plotter/cmd_xy publish
 *   - snap          -> /plotter/snap (Trigger, response.message=JSON)
 *
 * TBD 액션 (Phase 3-B):
 *   - goto_sec, add_sec, del_sec, sec_list, set_shelf
 *
 * MQTT API 명세: docs/mqtt_api.md 참조.
 */

#include <chrono>
#include <cmath>
#include <memory>
#include <optional>
#include <string>

#include "geometry_msgs/msg/point.hpp"
#include "geometry_msgs/msg/point_stamped.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/float64.hpp"
#include "std_msgs/msg/string.hpp"
#include "std_srvs/srv/trigger.hpp"

#include "plotter_section_interfaces/srv/goto_section.hpp"

#include <nlohmann/json.hpp>

using json = nlohmann::json;
using namespace std::chrono_literals;

class PlotterMqttRouter : public rclcpp::Node
{
public:
  PlotterMqttRouter()
  : Node("plotter_mqtt_router")
  {
    // ===== goto_xy 도착 대기 파라미터 =====
    declare_parameter<double>("goto_tol_mm", 1.0);
    declare_parameter<double>("goto_settle_s", 2.0);
    declare_parameter<double>("goto_timeout_s", 60.0);
    // Z 미세조정 (move_z 응답 타이밍 계산용)
    declare_parameter<double>("z_rate_mm_per_s", 4.0);
    declare_parameter<double>("z_travel_max_mm", 80.0);
    declare_parameter<double>("z_post_settle_s", 0.3);
    goto_tol_mm_     = get_parameter("goto_tol_mm").as_double();
    goto_settle_s_   = get_parameter("goto_settle_s").as_double();
    goto_timeout_s_  = get_parameter("goto_timeout_s").as_double();
    z_rate_mm_per_s_ = get_parameter("z_rate_mm_per_s").as_double();
    z_travel_max_mm_ = get_parameter("z_travel_max_mm").as_double();
    z_post_settle_s_ = get_parameter("z_post_settle_s").as_double();

    // ===== 모터 인터페이스 =====
    cmd_xy_pub_ = create_publisher<geometry_msgs::msg::Point>(
      "/plotter/cmd_xy", 10);
    cmd_z_pub_ = create_publisher<std_msgs::msg::Float64>(
      "/plotter/cmd_z", 10);
    state_sub_ = create_subscription<geometry_msgs::msg::PointStamped>(
      "/plotter/state", 10,
      std::bind(&PlotterMqttRouter::on_state, this, std::placeholders::_1));

    // ===== MQTT 브리지 토픽 (plotter_mqtt 노드와 페어링) =====
    mqtt_in_sub_ = create_subscription<std_msgs::msg::String>(
      "/mqtt_in", 10,
      std::bind(&PlotterMqttRouter::on_mqtt_in, this, std::placeholders::_1));
    mqtt_out_pub_ = create_publisher<std_msgs::msg::String>("/mqtt_out", 10);

    // ===== 서비스 클라이언트 =====
    home_client_ = create_client<std_srvs::srv::Trigger>("/plotter/home");
    stop_client_ = create_client<std_srvs::srv::Trigger>("/plotter/stop");
    snap_client_ = create_client<std_srvs::srv::Trigger>("/plotter/snap");
    z_home_client_ = create_client<std_srvs::srv::Trigger>("/plotter/z_home");
    goto_sec_client_ = create_client<
      plotter_section_interfaces::srv::GotoSection>("/section/goto");

    // ===== goto_xy 폴링 타이머 =====
    poll_timer_ = create_wall_timer(
      50ms, std::bind(&PlotterMqttRouter::poll_pending_goto, this));

    RCLCPP_INFO(get_logger(),
                "plotter_mqtt_router ready. "
                "goto_xy: tol=%.2fmm settle=%.2fs timeout=%.1fs, "
                "z_rate=%.2fmm/s z_max=%.1fmm",
                goto_tol_mm_, goto_settle_s_, goto_timeout_s_,
                z_rate_mm_per_s_, z_travel_max_mm_);
  }

private:
  // ============================================================
  //  상태 캐싱
  // ============================================================
  void on_state(const geometry_msgs::msg::PointStamped::SharedPtr msg)
  {
    current_x_ = msg->point.x;
    current_y_ = msg->point.y;
    current_z_ = msg->point.z;
    state_received_ = true;
  }

  // ============================================================
  //  MQTT 메시지 진입점
  // ============================================================
  void on_mqtt_in(const std_msgs::msg::String::SharedPtr msg)
  {
    json j;
    try {
      j = json::parse(msg->data);
    } catch (const std::exception & e) {
      RCLCPP_WARN(get_logger(), "JSON parse fail: %s | raw=%s",
                  e.what(), msg->data.c_str());
      return;  // T_ID 모르므로 응답 못 함
    }

    if (!j.contains("action") || !j.contains("T_ID")) {
      RCLCPP_WARN(get_logger(), "missing T_ID or action: %s",
                  msg->data.c_str());
      return;
    }

    std::string t_id = j["T_ID"].get<std::string>();
    std::string action = j["action"].get<std::string>();
    json param = j.value("param", json::object());

    RCLCPP_INFO(get_logger(), "recv action=%s T_ID=%s",
                action.c_str(), t_id.c_str());

    if (action == "home") {
      handle_home(t_id);
    } else if (action == "stop") {
      handle_stop(t_id);
    } else if (action == "get_position") {
      handle_get_position(t_id);
    } else if (action == "goto_xy") {
      handle_goto_xy(t_id, param);
    } else if (action == "goto_sec") {
      handle_goto_sec(t_id, param);
    } else if (action == "snap") {
      handle_snap(t_id);
    } else if (action == "move_z") {
      handle_move_z(t_id, param);
    } else if (action == "z_home") {
      handle_z_home(t_id);
    } else {
      send_error(t_id, "unsupported action: " + action);
    }
  }

  // ============================================================
  //  응답 publish
  // ============================================================
  void publish_response(const json & resp)
  {
    std_msgs::msg::String msg;
    msg.data = resp.dump();
    mqtt_out_pub_->publish(msg);
    RCLCPP_DEBUG(get_logger(), "send %s", msg.data.c_str());
  }

  void send_error(const std::string & t_id, const std::string & reason)
  {
    json resp = {
      {"T_ID", t_id},
      {"bool", false},
      {"error", reason}
    };
    publish_response(resp);
    RCLCPP_WARN(get_logger(), "[%s] error: %s",
                t_id.c_str(), reason.c_str());
  }

  // ============================================================
  //  Action: home
  //
  //  응답 (mqtt_api.md §5-9):
  //    {"T_ID": "...", "bool": true}
  // ============================================================
  void handle_home(const std::string & t_id)
  {
    if (!home_client_->wait_for_service(500ms)) {
      send_error(t_id, "home service unavailable");
      return;
    }
    finish_pending_goto(false, "interrupted by home");
    auto req = std::make_shared<std_srvs::srv::Trigger::Request>();
    home_client_->async_send_request(
      req,
      [this, t_id](rclcpp::Client<std_srvs::srv::Trigger>::SharedFuture future) {
        auto result = future.get();
        json resp = {
          {"T_ID", t_id},
          {"bool", result->success}
        };
        publish_response(resp);
      });
  }

  // ============================================================
  //  Action: stop
  //
  //  응답 (mqtt_api.md §5-7):
  //    {"T_ID": "...", "bool": true,
  //     "data": {"type": "SECTION", "num": "1"}}
  //
  //  TODO: data.type/num은 가장 가까운 섹션 검색 알고리즘 (별도 구현 예정).
  //        현재는 stub으로 ("SECTION", "1") 반환.
  // ============================================================
  void handle_stop(const std::string & t_id)
  {
    if (!stop_client_->wait_for_service(500ms)) {
      send_error(t_id, "stop service unavailable");
      return;
    }
    finish_pending_goto(false, "interrupted by stop");
    auto req = std::make_shared<std_srvs::srv::Trigger::Request>();
    stop_client_->async_send_request(
      req,
      [this, t_id](rclcpp::Client<std_srvs::srv::Trigger>::SharedFuture future) {
        auto result = future.get();
        // TODO: 가장 가까운 섹션 검색 (현재 stub)
        json resp = {
          {"T_ID", t_id},
          {"bool", result->success},
          {"data", {
            {"type", "SECTION"},
            {"num", "1"}
          }}
        };
        publish_response(resp);
      });
  }

  // ============================================================
  //  Action: get_position
  //
  //  응답 (mqtt_api.md §5-10):
  //    {"T_ID": "...",
  //     "data": {"p_x": 100.0, "p_y": 50.0, "bool": true}}
  //
  //  bool은 캐시된 state가 있는지 (false면 아직 state 못 받음).
  // ============================================================
  void handle_get_position(const std::string & t_id)
  {
    json resp = {
      {"T_ID", t_id},
      {"data", {
        {"p_x", current_x_},
        {"p_y", current_y_},
        {"p_z", current_z_},
        {"bool", state_received_}
      }}
    };
    publish_response(resp);
  }

  // ============================================================
  //  Action: goto_xy
  //
  //  요청 param (mqtt_api.md §5-1):
  //    {"dir": "+x"|"-x"|"+y"|"-y", "dist": <number, mm>}
  //
  //  처리:
  //    target = current + (dx, dy)  ->  /plotter/cmd_xy publish
  //    pending_goto_에 등록 -> poll_pending_goto가 도달+안정화 확인 후 응답.
  //
  //  응답 (mqtt_api.md §5-1, 구조 동일):
  //    {"T_ID", "dir", "dist", "bool",
  //     "data": {"T_ID", "dir", "dist", "bool"}}  (외부/data 중복은 의도)
  //  응답 시점: target ± goto_tol_mm 도달 후 goto_settle_s 경과 시.
  //  실패 응답(bool=false)은 goto_timeout_s 초과, stop/home 인터럽트, 동시 명령 거부.
  // ============================================================
  void handle_goto_xy(const std::string & t_id, const json & param)
  {
    if (pending_goto_.has_value()) {
      send_error(t_id, "another goto_xy in progress");
      return;
    }
    if (!param.contains("dir") || !param.contains("dist")) {
      send_error(t_id, "goto_xy needs param.dir and param.dist");
      return;
    }
    std::string dir;
    double dist = 0.0;
    try {
      dir = param["dir"].get<std::string>();
      dist = param["dist"].get<double>();
    } catch (const std::exception & e) {
      send_error(t_id, std::string("goto_xy param type error: ") + e.what());
      return;
    }

    double dx = 0.0, dy = 0.0;
    if (dir == "+x") {
      dx = dist;
    } else if (dir == "-x") {
      dx = -dist;
    } else if (dir == "+y") {
      dy = dist;
    } else if (dir == "-y") {
      dy = -dist;
    } else {
      send_error(t_id, "unsupported dir: " + dir);
      return;
    }

    geometry_msgs::msg::Point target;
    target.x = current_x_ + dx;
    target.y = current_y_ + dy;
    cmd_xy_pub_->publish(target);

    PendingGoto p;
    p.t_id     = t_id;
    p.dir      = dir;
    p.dist     = dist;
    p.target_x = target.x;
    p.target_y = target.y;
    p.t_cmd    = now();
    p.reached  = false;
    pending_goto_ = p;

    RCLCPP_INFO(get_logger(),
                "[%s] goto_xy %s %.2f mm -> target (%.2f, %.2f) — waiting arrival",
                t_id.c_str(), dir.c_str(), dist, target.x, target.y);
  }

  // ============================================================
  //  goto_xy 도달/안정화 폴링 (50ms 주기)
  // ============================================================
  void poll_pending_goto()
  {
    if (!pending_goto_.has_value()) {
      return;
    }
    auto & p = pending_goto_.value();
    rclcpp::Time now_t = now();
    double elapsed = (now_t - p.t_cmd).seconds();

    if (elapsed > goto_timeout_s_) {
      finish_pending_goto(false, "timeout");
      return;
    }

    if (!p.reached) {
      if (!state_received_) {
        return;
      }
      double dx = current_x_ - p.target_x;
      double dy = current_y_ - p.target_y;
      if (std::abs(dx) <= goto_tol_mm_ && std::abs(dy) <= goto_tol_mm_) {
        p.reached = true;
        p.t_reached = now_t;
        RCLCPP_INFO(get_logger(),
                    "[%s] reached target after %.3fs, settling %.2fs",
                    p.t_id.c_str(), elapsed, goto_settle_s_);
      }
      return;
    }

    double settled = (now_t - p.t_reached).seconds();
    if (settled >= goto_settle_s_) {
      finish_pending_goto(true, "");
    }
  }

  // ============================================================
  //  goto_xy 응답 발송 + pending 클리어
  //  명세 §5-1 응답 구조 그대로 (외부/data 중복 포함).
  // ============================================================
  void finish_pending_goto(bool success, const std::string & reason)
  {
    if (!pending_goto_.has_value()) {
      return;
    }
    auto p = pending_goto_.value();
    pending_goto_.reset();

    json inner = {
      {"T_ID", p.t_id},
      {"dir", p.dir},
      {"dist", p.dist},
      {"bool", success}
    };
    json resp = {
      {"T_ID", p.t_id},
      {"dir", p.dir},
      {"dist", p.dist},
      {"bool", success},
      {"data", inner}
    };
    if (!success && !reason.empty()) {
      resp["error"] = reason;
    }
    publish_response(resp);

    double total = (now() - p.t_cmd).seconds();
    RCLCPP_INFO(get_logger(),
                "[%s] goto_xy done bool=%s total=%.3fs%s",
                p.t_id.c_str(), success ? "true" : "false", total,
                reason.empty() ? "" : (" reason=" + reason).c_str());
  }

  // ============================================================
  //  Action: goto_sec (mqtt_api.md §5-2)
  //
  //  요청 param: {"type": "SECTION", "num": "<n>"}
  //  → 섹션 이름 (현재는 num 단독, §6에서 협의 중)
  //  → /section/goto 비동기 호출 (섹션 노드가 XY 도달 + Z 이동 시퀀스 책임)
  //
  //  응답 (§5-2):
  //    {T_ID, type, num, bool, data: {T_ID, type, num, bool, x, y, z}}
  // ============================================================
  void handle_goto_sec(const std::string & t_id, const json & param)
  {
    if (!param.contains("type") || !param.contains("num")) {
      send_error(t_id, "goto_sec needs param.type and param.num");
      return;
    }
    std::string type_str, num_str;
    try {
      type_str = param["type"].get<std::string>();
      num_str = param["num"].get<std::string>();
    } catch (const std::exception & e) {
      send_error(t_id, std::string("goto_sec param type error: ") + e.what());
      return;
    }

    if (!goto_sec_client_->wait_for_service(500ms)) {
      send_error(t_id, "/section/goto unavailable");
      return;
    }

    // 섹션 이름 결합 — 현재는 num 단독 ("1", "2") 가정. 백엔드 협의로 바뀌면 1줄 수정.
    std::string section_name = num_str;

    auto req = std::make_shared<
      plotter_section_interfaces::srv::GotoSection::Request>();
    req->name = section_name;

    goto_sec_client_->async_send_request(
      req,
      [this, t_id, type_str, num_str](
        rclcpp::Client<plotter_section_interfaces::srv::GotoSection>::SharedFuture future) {
        auto result = future.get();
        json inner = {
          {"T_ID", t_id},
          {"type", type_str},
          {"num",  num_str},
          {"bool", result->success},
          {"x",    result->x},
          {"y",    result->y},
          {"z",    result->z}
        };
        json resp = {
          {"T_ID", t_id},
          {"type", type_str},
          {"num",  num_str},
          {"bool", result->success},
          {"data", inner}
        };
        if (!result->success) {
          resp["error"] = result->message;
        }
        publish_response(resp);
        RCLCPP_INFO(get_logger(),
          "[%s] goto_sec %s/%s bool=%s msg=%s",
          t_id.c_str(), type_str.c_str(), num_str.c_str(),
          result->success ? "true" : "false", result->message.c_str());
      });
  }

  // ============================================================
  //  Action: move_z (mqtt_api.md §5-11)
  //
  //  요청 param: {"dir": "+z"|"-z", "dist": <mm, 양수>}
  //  → signed delta mm = (dir 부호) × dist
  //  → /plotter/cmd_z (Float64) publish
  //  → distance/rate + z_post_settle_s 경과 후 응답
  //
  //  Z는 인코더 없는 시간 적분 추정 → 도착 확인 불가, 시간 기반만.
  //  안전 가드: 현재 추정 z + delta가 [0, z_travel_max_mm] 범위 밖이면 거부.
  // ============================================================
  void handle_move_z(const std::string & t_id, const json & param)
  {
    if (!param.contains("dir") || !param.contains("dist")) {
      send_error(t_id, "move_z needs param.dir and param.dist");
      return;
    }
    std::string dir;
    double dist = 0.0;
    try {
      dir = param["dir"].get<std::string>();
      dist = param["dist"].get<double>();
    } catch (const std::exception & e) {
      send_error(t_id, std::string("move_z param type error: ") + e.what());
      return;
    }
    if (dist <= 0.0) {
      send_error(t_id, "dist must be positive (use dir for sign)");
      return;
    }

    double delta = 0.0;
    if (dir == "+z") {
      delta = dist;
    } else if (dir == "-z") {
      delta = -dist;
    } else {
      send_error(t_id, "unsupported dir: " + dir + " (use +z/-z)");
      return;
    }

    double target = current_z_ + delta;
    if (target < 0.0 || target > z_travel_max_mm_) {
      send_error(t_id,
        "z out of [0," + std::to_string(z_travel_max_mm_) +
        "]mm (current=" + std::to_string(current_z_) +
        ", delta=" + std::to_string(delta) + ")");
      return;
    }
    if (z_rate_mm_per_s_ <= 0.0) {
      send_error(t_id, "z_rate_mm_per_s not configured");
      return;
    }

    std_msgs::msg::Float64 z_msg;
    z_msg.data = delta;
    cmd_z_pub_->publish(z_msg);

    double wait_s = dist / z_rate_mm_per_s_ + z_post_settle_s_;
    RCLCPP_INFO(get_logger(),
      "[%s] move_z %s %.2f mm -> delta=%+.2f, wait %.2fs",
      t_id.c_str(), dir.c_str(), dist, delta, wait_s);

    // wait_s가 짧을 수 있어 그냥 wall timer 1회로 응답 발송
    auto resp_callback = [this, t_id, dir, dist]() {
      json inner = {
        {"T_ID", t_id},
        {"dir",  dir},
        {"dist", dist},
        {"bool", true}
      };
      json resp = {
        {"T_ID", t_id},
        {"dir",  dir},
        {"dist", dist},
        {"bool", true},
        {"data", inner}
      };
      publish_response(resp);
      RCLCPP_INFO(get_logger(), "[%s] move_z done", t_id.c_str());
    };
    auto timer_ms = std::chrono::milliseconds(
      static_cast<int>(wait_s * 1000.0));
    auto one_shot = std::make_shared<rclcpp::TimerBase::SharedPtr>();
    *one_shot = create_wall_timer(
      timer_ms,
      [resp_callback, one_shot]() {
        resp_callback();
        (*one_shot)->cancel();
      });
  }

  // ============================================================
  //  Action: z_home (mqtt_api.md §5-12)
  //
  //  /plotter/z_home Trigger 호출 → 펌웨어 Z_HOME (z_est_mm=0).
  //  주의: 모터가 안 움직임. 카메라가 실제로 선반에 밀착돼 있을 때만 호출.
  // ============================================================
  void handle_z_home(const std::string & t_id)
  {
    if (!z_home_client_->wait_for_service(500ms)) {
      send_error(t_id, "z_home service unavailable");
      return;
    }
    auto req = std::make_shared<std_srvs::srv::Trigger::Request>();
    z_home_client_->async_send_request(
      req,
      [this, t_id](rclcpp::Client<std_srvs::srv::Trigger>::SharedFuture future) {
        auto result = future.get();
        json resp = {
          {"T_ID", t_id},
          {"bool", result->success}
        };
        if (!result->success) {
          resp["error"] = result->message;
        }
        publish_response(resp);
      });
  }

  // ============================================================
  //  Action: snap
  //
  //  /plotter/snap (Trigger) 호출.
  //  response.message가 JSON 문자열:
  //    {"image_name": "<ts>", "ext": "jpeg",
  //     "depth_name": "<ts>_depth", "depth_ext": "png"}
  //
  //  MQTT 응답 (mqtt_api.md §5-8):
  //    {"T_ID", "bool", "image_name", "ext", "depth_name", "depth_ext"}
  // ============================================================
  void handle_snap(const std::string & t_id)
  {
    if (!snap_client_->wait_for_service(500ms)) {
      send_error(t_id, "snap service unavailable");
      return;
    }
    auto req = std::make_shared<std_srvs::srv::Trigger::Request>();
    snap_client_->async_send_request(
      req,
      [this, t_id](rclcpp::Client<std_srvs::srv::Trigger>::SharedFuture future) {
        auto result = future.get();
        json resp;
        resp["T_ID"] = t_id;
        resp["bool"] = result->success;

        if (result->success) {
          // result->message는 snap 노드가 만든 JSON 문자열
          try {
            json info = json::parse(result->message);
            if (info.contains("image_name")) resp["image_name"] = info["image_name"];
            if (info.contains("ext"))        resp["ext"]        = info["ext"];
            if (info.contains("depth_name")) resp["depth_name"] = info["depth_name"];
            if (info.contains("depth_ext"))  resp["depth_ext"]  = info["depth_ext"];
          } catch (const std::exception & e) {
            resp["error"] = std::string("snap response parse fail: ") + e.what();
          }
        } else {
          resp["error"] = result->message;
        }

        publish_response(resp);
      });
  }

  // ===== 멤버 =====
  rclcpp::Publisher<geometry_msgs::msg::Point>::SharedPtr cmd_xy_pub_;
  rclcpp::Publisher<std_msgs::msg::Float64>::SharedPtr cmd_z_pub_;
  rclcpp::Subscription<geometry_msgs::msg::PointStamped>::SharedPtr state_sub_;
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr mqtt_in_sub_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr mqtt_out_pub_;

  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr home_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr stop_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr snap_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr z_home_client_;
  rclcpp::Client<plotter_section_interfaces::srv::GotoSection>::SharedPtr
    goto_sec_client_;

  rclcpp::TimerBase::SharedPtr poll_timer_;

  double current_x_{0.0};
  double current_y_{0.0};
  double current_z_{0.0};
  bool state_received_{false};

  // goto_xy 도착 대기 파라미터
  double goto_tol_mm_{1.0};
  double goto_settle_s_{2.0};
  double goto_timeout_s_{60.0};

  // move_z 시간 기반 응답 + 안전 가드
  double z_rate_mm_per_s_{4.0};
  double z_travel_max_mm_{80.0};
  double z_post_settle_s_{0.3};

  // 진행 중인 goto_xy (한 번에 하나만 허용)
  struct PendingGoto {
    std::string t_id;
    std::string dir;
    double dist{0.0};
    double target_x{0.0};
    double target_y{0.0};
    rclcpp::Time t_cmd;
    bool reached{false};
    rclcpp::Time t_reached;
  };
  std::optional<PendingGoto> pending_goto_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PlotterMqttRouter>());
  rclcpp::shutdown();
  return 0;
}
