/*
 * plotter_mqtt_router_node.cpp — MQTT JSON 명령을 ROS 인터페이스로 라우팅.
 *
 * 흐름:
 *   [Backend] --MQTT plotter/cmd--> [plotter_mqtt 브리지] --/mqtt_in--> [이 노드]
 *     이 노드: JSON 파싱 -> action 분기 -> ROS topic/service 호출
 *     응답 JSON -> /mqtt_out -> [plotter_mqtt 브리지] -> MQTT plotter/res
 *
 * 지원 액션 (XY 전용; Z는 별도 노드에서 담당):
 *   - set_home      -> /plotter/set_home (Trigger) — 영점 선언 (메모리상 0)
 *   - homing        -> /plotter/cmd_xy (Point(0,0)) — (0,0) 물리 이동
 *   - stop          -> /plotter/stop (Trigger) + 가까운 섹션 응답
 *   - get_position  -> 캐시된 /plotter/state
 *   - goto_xy       -> 현재 위치 + dir·dist -> /plotter/cmd_xy publish
 *   - goto_sec      -> /section/goto 서비스 호출 (XY 좌표만)
 *   - snap          -> /plotter/snap (Trigger, response.message=JSON)
 *
 * Z 관련 액션(move_z, z_home)은 본 라우터에서 다루지 않음 — Z 제어 노드가 별도 처리.
 * 응답 포맷: 전체 flat 구조 (data 래퍼 없음, 2026-05-16 확정).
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
#include "std_msgs/msg/string.hpp"
#include "std_msgs/msg/u_int8.hpp"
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
    goto_tol_mm_     = get_parameter("goto_tol_mm").as_double();
    goto_settle_s_   = get_parameter("goto_settle_s").as_double();
    goto_timeout_s_  = get_parameter("goto_timeout_s").as_double();

    // ===== 모터 인터페이스 (XY 전용) =====
    cmd_xy_pub_ = create_publisher<geometry_msgs::msg::Point>(
      "/plotter/cmd_xy", 10);
    state_sub_ = create_subscription<geometry_msgs::msg::PointStamped>(
      "/plotter/state", 10,
      std::bind(&PlotterMqttRouter::on_state, this, std::placeholders::_1));

    // XY 리미트 스위치 cached level — goto_xy/homing 송신 전 방향 게이팅.
    // motor_node 가 발행, 본 노드는 구독만 (2026-05-17, xy_limit_switches.md §6).
    limits_sub_ = create_subscription<std_msgs::msg::UInt8>(
      "/plotter/limits", 10,
      std::bind(&PlotterMqttRouter::on_limits, this, std::placeholders::_1));

    // ===== MQTT 브리지 토픽 (plotter_mqtt 노드와 페어링) =====
    mqtt_in_sub_ = create_subscription<std_msgs::msg::String>(
      "/mqtt_in", 10,
      std::bind(&PlotterMqttRouter::on_mqtt_in, this, std::placeholders::_1));
    mqtt_out_pub_ = create_publisher<std_msgs::msg::String>("/mqtt_out", 10);

    // ===== 서비스 클라이언트 =====
    set_home_client_ = create_client<std_srvs::srv::Trigger>("/plotter/set_home");
    stop_client_ = create_client<std_srvs::srv::Trigger>("/plotter/stop");
    snap_client_ = create_client<std_srvs::srv::Trigger>("/plotter/snap");
    goto_sec_client_ = create_client<
      plotter_section_interfaces::srv::GotoSection>("/section/goto");

    // ===== goto_xy 폴링 타이머 =====
    poll_timer_ = create_wall_timer(
      50ms, std::bind(&PlotterMqttRouter::poll_pending_goto, this));

    RCLCPP_INFO(get_logger(),
                "plotter_mqtt_router ready (XY only). "
                "goto_xy: tol=%.2fmm settle=%.2fs timeout=%.1fs",
                goto_tol_mm_, goto_settle_s_, goto_timeout_s_);
  }

private:
  // mqtt_api_v4.md §9 — 좌표는 mm, 소수점 한 자리.
  static double round1(double v) { return std::round(v * 10.0) / 10.0; }

  // ============================================================
  //  상태 캐싱
  // ============================================================
  void on_limits(const std_msgs::msg::UInt8::SharedPtr msg)
  {
    // bit 0 = X- pressed, bit 1 = Y- pressed (motor_node 의 publish_limits 와 정합).
    bool new_x = (msg->data & 0x01) != 0;
    bool new_y = (msg->data & 0x02) != 0;

    // Mid-motion HIT 감지: 진행 중 pending_goto 가 있는데 limit 이 새로 눌리면
    // (rising edge) 펌웨어 ISR 이 양 모터를 정지시킨 것 → 도달 불가능 →
    // timeout 안 기다리고 즉시 abort 응답. xy_limit_switches.md §2-1 (나) 시나리오.
    bool x_rising = new_x && !x_limit_pressed_;
    bool y_rising = new_y && !y_limit_pressed_;

    x_limit_pressed_ = new_x;
    y_limit_pressed_ = new_y;

    if ((x_rising || y_rising) && pending_goto_.has_value()) {
      std::string err;
      if (x_rising && y_rising)  err = "limit_xy_active";
      else if (x_rising)         err = "limit_x_active";
      else                       err = "limit_y_active";
      RCLCPP_WARN(get_logger(),
        "[%s] mid-motion HIT (%s) — aborting pending goto",
        pending_goto_->t_id.c_str(), err.c_str());
      finish_pending_goto(false, err);
    }
  }

  // limit PRESSED 상태에서 dx, dy 방향이 금지 성분을 포함하는지 검사.
  // 반환: "" (통과) / "limit_x_active" / "limit_y_active" / "limit_xy_active"
  // motor_node 의 on_cmd_xy 검사와 동일한 규칙 (xy_limit_switches.md §5-3).
  std::string check_limit_block(double dx, double dy) const
  {
    bool block_x = x_limit_pressed_ && dx < 0.0;
    bool block_y = y_limit_pressed_ && dy < 0.0;
    if (block_x && block_y) return "limit_xy_active";
    if (block_x)            return "limit_x_active";
    if (block_y)            return "limit_y_active";
    return "";
  }

  void on_state(const geometry_msgs::msg::PointStamped::SharedPtr msg)
  {
    current_x_ = msg->point.x;
    current_y_ = msg->point.y;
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
    // mqtt_api_v4.md §3-1: scan_id는 snap에 포함, 로그/추적용. 응답에 echo 안 함.
    std::string scan_id_str;
    if (j.contains("scan_id")) {
      try {
        scan_id_str = std::to_string(j["scan_id"].get<int64_t>());
      } catch (...) {
        scan_id_str = j["scan_id"].dump();
      }
    }

    RCLCPP_INFO(get_logger(), "recv action=%s T_ID=%s%s%s",
                action.c_str(), t_id.c_str(),
                scan_id_str.empty() ? "" : " scan_id=",
                scan_id_str.c_str());

    // mqtt_api_v4.md §4 + §6-8-2:
    //   snap 처리 중에는 stop 외 어떤 명령도 처리하지 않음.
    if (snap_in_progress_ && action != "stop") {
      send_error(t_id, "snap in progress (busy)");
      return;
    }

    if (action == "set_home") {
      handle_set_home(t_id);
    } else if (action == "homing") {
      handle_homing(t_id);
    } else if (action == "stop") {
      handle_stop(t_id);
    } else if (action == "get_position") {
      handle_get_position(t_id);
    } else if (action == "goto_xy") {
      handle_goto_xy(t_id, param);
    } else if (action == "goto_sec") {
      handle_goto_sec(t_id, param);
    } else if (action == "snap") {
      handle_snap(t_id, scan_id_str);
    } else if (action == "move_z" || action == "z_home") {
      // Z 제어는 z_servo_node 가 단독 처리 (mqtt_z_api.md §5-7, 본 파일 L18).
      // 라우터는 분기 인식만 하고 응답 발송 안 함 — z_servo_node 가 별도 plotter/res
      // 발행. fall-through 거부 ("unsupported action") 를 막아 같은 T_ID 응답 충돌
      // 방지가 본 분기의 목적.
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
  //  Action: set_home (mqtt_api.md §5-9)
  //
  //  현재 모터 위치를 그대로 두고 좌표값만 (0,0)으로 재정의.
  //  /plotter/set_home Trigger → 펌웨어 HOME <id> (현재 위치를 0으로 선언).
  //
  //  응답: {"T_ID": "...", "bool": true}
  // ============================================================
  void handle_set_home(const std::string & t_id)
  {
    if (!set_home_client_->wait_for_service(500ms)) {
      send_error(t_id, "set_home service unavailable");
      return;
    }
    finish_pending_goto(false, "interrupted by set_home");
    auto req = std::make_shared<std_srvs::srv::Trigger::Request>();
    set_home_client_->async_send_request(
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
  //  Action: homing (mqtt_api.md §5-13)
  //
  //  캐리지를 (0,0) 절대 좌표로 물리 이동. 좌표값 재정의는 없음.
  //  /plotter/cmd_xy 토픽에 Point(0,0) publish → goto_xy와 동일한
  //  도달 폴링 경로로 응답.
  //
  //  응답: {"T_ID": "...", "bool": true}
  // ============================================================
  void handle_homing(const std::string & t_id)
  {
    if (pending_goto_.has_value()) {
      send_error(t_id, "another goto_xy in progress");
      return;
    }

    // homing 은 (0,0) 으로 이동 — dx = -current_x_, dy = -current_y_.
    // 현재 X- 또는 Y- 가 PRESSED 면 그쪽 방향 음수 성분이 있으므로 거부.
    //   (이미 코너 근처에 있는 정상 케이스라면 dx=0/dy=0 으로 통과)
    double dx = -current_x_;
    double dy = -current_y_;
    std::string limit_err = check_limit_block(dx, dy);
    if (!limit_err.empty()) {
      json resp = {
        {"T_ID", t_id},
        {"bool", false},
        {"error", limit_err}
      };
      publish_response(resp);
      RCLCPP_WARN(get_logger(),
        "[%s] homing rejected: %s (from %.2f, %.2f)",
        t_id.c_str(), limit_err.c_str(), current_x_, current_y_);
      return;
    }

    geometry_msgs::msg::Point target;
    target.x = 0.0;
    target.y = 0.0;
    cmd_xy_pub_->publish(target);

    PendingGoto p;
    p.t_id     = t_id;
    p.op_type  = "homing";
    p.dir      = "";
    p.dist     = 0.0;
    p.target_x = 0.0;
    p.target_y = 0.0;
    p.t_cmd    = now();
    p.reached  = false;
    pending_goto_ = p;

    RCLCPP_INFO(get_logger(),
                "[%s] homing -> target (0.00, 0.00) — waiting arrival",
                t_id.c_str());
  }

  // ============================================================
  //  Action: stop
  //
  //  응답 (mqtt_api.md §5-7, flat):
  //    {"T_ID": "...", "bool": true,
  //     "nearest_type": "SECTION", "nearest_num": "1"}
  //
  //  TODO: nearest_type/nearest_num은 가장 가까운 섹션 검색 알고리즘 (별도 구현 예정).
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
          {"nearest_type", "SECTION"},
          {"nearest_num", "1"}
        };
        publish_response(resp);
      });
  }

  // ============================================================
  //  Action: get_position
  //
  //  응답 (mqtt_api.md §5-10, flat):
  //    {"T_ID": "...", "p_x": 100.0, "p_y": 50.0, "bool": true}
  //
  //  bool은 캐시된 state가 있는지 (false면 아직 state 못 받음).
  //  Z 좌표 미포함 — Z SSoT는 Jetson 펌웨어 (2026-05-16 확정).
  // ============================================================
  void handle_get_position(const std::string & t_id)
  {
    json resp = {
      {"T_ID", t_id},
      {"p_x", round1(current_x_)},
      {"p_y", round1(current_y_)},
      {"bool", state_received_}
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

    // XY 리미트 스위치 게이팅 — 금지 방향이면 즉시 에러 응답
    // (timeout 안 기다리고 백엔드에 명확한 사유 전달).
    std::string limit_err = check_limit_block(dx, dy);
    if (!limit_err.empty()) {
      json resp = {
        {"T_ID", t_id},
        {"dir",  dir},
        {"dist", round1(dist)},
        {"bool", false},
        {"error", limit_err}
      };
      publish_response(resp);
      RCLCPP_WARN(get_logger(),
        "[%s] goto_xy %s %.2f rejected: %s",
        t_id.c_str(), dir.c_str(), dist, limit_err.c_str());
      return;
    }

    geometry_msgs::msg::Point target;
    target.x = current_x_ + dx;
    target.y = current_y_ + dy;
    cmd_xy_pub_->publish(target);

    PendingGoto p;
    p.t_id     = t_id;
    p.op_type  = "goto_xy";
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

    json resp;
    if (p.op_type == "homing") {
      // mqtt_api.md §5-13: 단순 {T_ID, bool}.
      resp = {
        {"T_ID", p.t_id},
        {"bool", success}
      };
    } else {
      // mqtt_api.md §5-1 goto_xy: flat 응답 (2026-05-16 확정).
      double dist_r = round1(p.dist);
      resp = {
        {"T_ID", p.t_id},
        {"dir", p.dir},
        {"dist", dist_r},
        {"bool", success}
      };
    }
    if (!success && !reason.empty()) {
      resp["error"] = reason;
    }
    publish_response(resp);

    double total = (now() - p.t_cmd).seconds();
    RCLCPP_INFO(get_logger(),
                "[%s] %s done bool=%s total=%.3fs%s",
                p.t_id.c_str(), p.op_type.c_str(),
                success ? "true" : "false", total,
                reason.empty() ? "" : (" reason=" + reason).c_str());
  }

  // ============================================================
  //  Action: goto_sec (mqtt_api.md §5-2)
  //
  //  요청 param: {"type": "SECTION", "num": "<n>"}
  //  → 섹션 이름 (현재는 num 단독, §6에서 협의 중)
  //  → /section/goto 비동기 호출 (섹션 노드가 XY 도달 + Z 이동 시퀀스 책임)
  //
  //  응답 (§5-2, flat 2026-05-16):
  //    {T_ID, type, num, bool, x, y}
  //    (z 필드는 Z 노드 분리로 본 라우터에서 제거. 명세 §5-2의 z는 0으로 가정.)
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
        // mqtt_api.md §5-2: flat 응답 (XY만 — Z는 별도 노드 담당).
        json resp = {
          {"T_ID", t_id},
          {"type", type_str},
          {"num",  num_str},
          {"bool", result->success},
          {"x",    round1(result->x)},
          {"y",    round1(result->y)}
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
  // mqtt_api_v4.md §6-8 — snap (RGB only, depth 제거).
  // busy 가드: snap_in_progress_를 service 호출 직전에 set,
  // 응답 콜백에서 clear. on_mqtt_in이 이 플래그 보면 stop 외 명령 거부.
  // scan_id는 로깅 전용 (응답 echo 안 함, v4 §3-1).
  void handle_snap(const std::string & t_id, const std::string & scan_id_str)
  {
    if (!snap_client_->wait_for_service(500ms)) {
      send_error(t_id, "snap service unavailable");
      return;
    }
    snap_in_progress_ = true;
    RCLCPP_INFO(get_logger(), "[%s] snap start%s%s",
                t_id.c_str(),
                scan_id_str.empty() ? "" : " scan_id=",
                scan_id_str.c_str());
    auto req = std::make_shared<std_srvs::srv::Trigger::Request>();
    snap_client_->async_send_request(
      req,
      [this, t_id, scan_id_str](
        rclcpp::Client<std_srvs::srv::Trigger>::SharedFuture future) {
        auto result = future.get();
        json resp;
        resp["T_ID"] = t_id;
        resp["bool"] = result->success;

        if (result->success) {
          try {
            json info = json::parse(result->message);
            if (info.contains("image_name")) resp["image_name"] = info["image_name"];
            if (info.contains("ext"))        resp["ext"]        = info["ext"];
          } catch (const std::exception & e) {
            resp["error"] = std::string("snap response parse fail: ") + e.what();
          }
        } else {
          resp["error"] = result->message;
        }

        publish_response(resp);
        snap_in_progress_ = false;
        RCLCPP_INFO(get_logger(), "[%s] snap done bool=%s%s%s",
                    t_id.c_str(), result->success ? "true" : "false",
                    scan_id_str.empty() ? "" : " scan_id=",
                    scan_id_str.c_str());
      });
  }

  // ===== 멤버 =====
  rclcpp::Publisher<geometry_msgs::msg::Point>::SharedPtr cmd_xy_pub_;
  rclcpp::Subscription<geometry_msgs::msg::PointStamped>::SharedPtr state_sub_;
  rclcpp::Subscription<std_msgs::msg::UInt8>::SharedPtr limits_sub_;
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr mqtt_in_sub_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr mqtt_out_pub_;

  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr set_home_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr stop_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr snap_client_;
  rclcpp::Client<plotter_section_interfaces::srv::GotoSection>::SharedPtr
    goto_sec_client_;

  rclcpp::TimerBase::SharedPtr poll_timer_;

  double current_x_{0.0};
  double current_y_{0.0};
  bool state_received_{false};

  // XY 리미트 cached level — motor_node 의 /plotter/limits 가 push 발행.
  // 부팅 직후 한 번 발행되므로 첫 명령 전에 동기화 완료 (motor_node 의 LIMITS_INFO 쿼리).
  bool x_limit_pressed_{false};
  bool y_limit_pressed_{false};

  // snap 처리 중 stop 외 명령 거부.
  // 단일 executor 가정 시 on_mqtt_in과 콜백이 같은 스레드 → atomic 불필요.
  bool snap_in_progress_{false};

  // goto_xy 도착 대기 파라미터
  double goto_tol_mm_{1.0};
  double goto_settle_s_{2.0};
  double goto_timeout_s_{60.0};

  // 진행 중인 XY 이동 (goto_xy 또는 homing; 한 번에 하나만 허용)
  struct PendingGoto {
    std::string t_id;
    std::string op_type{"goto_xy"};  // "goto_xy" | "homing"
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
