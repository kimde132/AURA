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
#include <memory>
#include <string>

#include "geometry_msgs/msg/point.hpp"
#include "geometry_msgs/msg/point_stamped.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/string.hpp"
#include "std_srvs/srv/trigger.hpp"

#include <nlohmann/json.hpp>

using json = nlohmann::json;
using namespace std::chrono_literals;

class PlotterMqttRouter : public rclcpp::Node
{
public:
  PlotterMqttRouter()
  : Node("plotter_mqtt_router")
  {
    // ===== 모터 인터페이스 =====
    cmd_xy_pub_ = create_publisher<geometry_msgs::msg::Point>(
      "/plotter/cmd_xy", 10);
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

    RCLCPP_INFO(get_logger(), "plotter_mqtt_router ready. Listening on /mqtt_in.");
  }

private:
  // ============================================================
  //  상태 캐싱
  // ============================================================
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
    } else if (action == "snap") {
      handle_snap(t_id);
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
  //    target_x = current_x + dx, target_y = current_y + dy
  //    /plotter/cmd_xy 토픽으로 publish
  //
  //  응답:
  //    {"T_ID", "dir", "dist", "bool",
  //     "data": {"T_ID", "dir", "dist", "bool"}}  (외부/data 중복은 의도)
  //
  //  현재 한계:
  //    - 응답 즉시 (도착 대기 X). 도착 추적은 향후 추가.
  //    - dir은 "+x"/"-x"/"+y"/"-y"만 지원. (백엔드 협의 후 변경 가능)
  // ============================================================
  void handle_goto_xy(const std::string & t_id, const json & param)
  {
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

    RCLCPP_INFO(get_logger(),
                "[%s] goto_xy %s %.2f mm -> target (%.2f, %.2f)",
                t_id.c_str(), dir.c_str(), dist, target.x, target.y);

    // 즉시 응답 (도착 추적은 향후 추가)
    json inner = {
      {"T_ID", t_id},
      {"dir", dir},
      {"dist", dist},
      {"bool", true}
    };
    json resp = {
      {"T_ID", t_id},
      {"dir", dir},
      {"dist", dist},
      {"bool", true},
      {"data", inner}
    };
    publish_response(resp);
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
  rclcpp::Subscription<geometry_msgs::msg::PointStamped>::SharedPtr state_sub_;
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr mqtt_in_sub_;
  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr mqtt_out_pub_;

  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr home_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr stop_client_;
  rclcpp::Client<std_srvs::srv::Trigger>::SharedPtr snap_client_;

  double current_x_{0.0};
  double current_y_{0.0};
  bool state_received_{false};
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PlotterMqttRouter>());
  rclcpp::shutdown();
  return 0;
}
