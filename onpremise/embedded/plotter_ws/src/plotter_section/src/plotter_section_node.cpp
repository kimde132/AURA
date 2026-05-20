#include <atomic>
#include <chrono>
#include <cmath>
#include <memory>
#include <string>
#include <thread>

#include "geometry_msgs/msg/point.hpp"
#include "geometry_msgs/msg/point_stamped.hpp"
#include "rclcpp/executors/multi_threaded_executor.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_srvs/srv/trigger.hpp"

#include "plotter_section/section_store.hpp"
#include "plotter_section_interfaces/msg/section.hpp"
#include "plotter_section_interfaces/srv/add_section.hpp"
#include "plotter_section_interfaces/srv/goto_section.hpp"
#include "plotter_section_interfaces/srv/list_sections.hpp"
#include "plotter_section_interfaces/srv/remove_section.hpp"
#include "plotter_section_interfaces/srv/set_shelf.hpp"

namespace pi = plotter_section_interfaces;
using namespace plotter_section;
using namespace std::chrono_literals;

// XY 전용 섹션 노드. Z축 이동/제어는 별도 노드에서 담당.
class PlotterSectionNode : public rclcpp::Node
{
public:
  PlotterSectionNode()
  : Node("plotter_section_node")
  {
    declare_parameter<std::string>(
      "config_path",
      "/home/s302/S14P31S302/onpremise/embedded/plotter_ws/src/plotter_section/config/sections.yaml");
    declare_parameter<bool>("autosave", true);

    // goto 시퀀스 (XY 도달 폴링)
    declare_parameter<double>("goto_tol_mm", 1.0);
    declare_parameter<double>("goto_settle_s", 2.0);
    declare_parameter<double>("goto_timeout_s", 60.0);

    config_path_ = get_parameter("config_path").as_string();
    autosave_ = get_parameter("autosave").as_bool();
    goto_tol_mm_ = get_parameter("goto_tol_mm").as_double();
    goto_settle_s_ = get_parameter("goto_settle_s").as_double();
    goto_timeout_s_ = get_parameter("goto_timeout_s").as_double();

    if (store_.load(config_path_)) {
      RCLCPP_INFO(
        get_logger(), "loaded %zu sections (shelf %.1fx%.1f mm) from %s",
        store_.all().size(), store_.shelf().width, store_.shelf().height,
        config_path_.c_str());
    } else {
      RCLCPP_WARN(
        get_logger(), "could not load %s — starting empty",
        config_path_.c_str());
    }

    cmd_pub_ = create_publisher<geometry_msgs::msg::Point>("/plotter/cmd_xy", 10);

    // on_goto 는 서비스 콜백 안에서 최대 goto_timeout_s 동안 blocking 폴링.
    // state_sub_ 가 같은 MutuallyExclusive 그룹이면 on_goto 실행 중 state 콜백이
    // 절대 호출되지 않아 current_x_/y_ 가 업데이트되지 않으므로 반드시 별도 그룹.
    auto state_cbg = create_callback_group(
      rclcpp::CallbackGroupType::MutuallyExclusive);
    rclcpp::SubscriptionOptions state_sub_opts;
    state_sub_opts.callback_group = state_cbg;
    state_sub_ = create_subscription<geometry_msgs::msg::PointStamped>(
      "/plotter/state", 10,
      [this](const geometry_msgs::msg::PointStamped::SharedPtr m) {
        current_x_.store(m->point.x);
        current_y_.store(m->point.y);
        state_received_.store(true);
      },
      state_sub_opts);

    add_srv_ = create_service<pi::srv::AddSection>(
      "/section/add",
      std::bind(&PlotterSectionNode::on_add, this,
                std::placeholders::_1, std::placeholders::_2));
    remove_srv_ = create_service<pi::srv::RemoveSection>(
      "/section/remove",
      std::bind(&PlotterSectionNode::on_remove, this,
                std::placeholders::_1, std::placeholders::_2));
    goto_srv_ = create_service<pi::srv::GotoSection>(
      "/section/goto",
      std::bind(&PlotterSectionNode::on_goto, this,
                std::placeholders::_1, std::placeholders::_2));
    list_srv_ = create_service<pi::srv::ListSections>(
      "/section/list",
      std::bind(&PlotterSectionNode::on_list, this,
                std::placeholders::_1, std::placeholders::_2));
    set_shelf_srv_ = create_service<pi::srv::SetShelf>(
      "/section/set_shelf",
      std::bind(&PlotterSectionNode::on_set_shelf, this,
                std::placeholders::_1, std::placeholders::_2));
    save_srv_ = create_service<std_srvs::srv::Trigger>(
      "/section/save",
      std::bind(&PlotterSectionNode::on_save, this,
                std::placeholders::_1, std::placeholders::_2));
    reload_srv_ = create_service<std_srvs::srv::Trigger>(
      "/section/reload",
      std::bind(&PlotterSectionNode::on_reload, this,
                std::placeholders::_1, std::placeholders::_2));
  }

private:
  void maybe_save()
  {
    if (autosave_ && !store_.save(config_path_)) {
      RCLCPP_ERROR(get_logger(), "autosave failed: %s", config_path_.c_str());
    }
  }

  void on_add(
    const std::shared_ptr<pi::srv::AddSection::Request> req,
    std::shared_ptr<pi::srv::AddSection::Response> res)
  {
    Section s{req->name, req->x, req->y};
    auto err = store_.add(s);
    if (err) {
      res->success = false;
      res->message = *err;
      RCLCPP_WARN(get_logger(), "add %s failed: %s", req->name.c_str(), err->c_str());
      return;
    }
    res->success = true;
    res->message = "added";
    maybe_save();
    RCLCPP_INFO(
      get_logger(),
      "add %s: x=%.2f y=%.2f",
      s.name.c_str(), s.x, s.y);
  }

  void on_remove(
    const std::shared_ptr<pi::srv::RemoveSection::Request> req,
    std::shared_ptr<pi::srv::RemoveSection::Response> res)
  {
    auto err = store_.remove(req->name);
    if (err) {
      res->success = false;
      res->message = *err;
      return;
    }
    res->success = true;
    res->message = "removed";
    maybe_save();
    RCLCPP_INFO(get_logger(), "remove %s", req->name.c_str());
  }

  // goto 시퀀스 (XY 전용, multi-threaded executor 가정):
  //   1) cmd_xy publish (x, y)
  //   2) /plotter/state 폴링으로 XY 도달 (±goto_tol_mm) 확인
  //   3) goto_settle_s 안정화 대기
  //   4) 응답
  //
  // Z 이동은 본 노드 책임 아님 (Z 제어 노드가 별도 트리거).
  //
  // 실패 조건:
  //   - 섹션 없음
  //   - goto_timeout_s 초과 → success=false
  //   - state를 한 번도 못 받음(노드 미기동) → 같이 timeout으로 처리
  void on_goto(
    const std::shared_ptr<pi::srv::GotoSection::Request> req,
    std::shared_ptr<pi::srv::GotoSection::Response> res)
  {
    auto s = store_.find(req->name);
    if (!s) {
      res->success = false;
      res->message = "section not found: " + req->name;
      return;
    }

    geometry_msgs::msg::Point p;
    p.x = s->x;
    p.y = s->y;
    p.z = 0.0;  // XY 토픽이라 z 필드는 무시됨
    cmd_pub_->publish(p);
    RCLCPP_INFO(get_logger(),
      "goto %s -> XY=(%.2f, %.2f)",
      req->name.c_str(), s->x, s->y);

    // ----- 2) XY 도달 폴링 -----
    auto t_start = now();
    bool reached = false;
    while ((now() - t_start).seconds() < goto_timeout_s_) {
      if (state_received_.load()) {
        double dx = current_x_.load() - s->x;
        double dy = current_y_.load() - s->y;
        if (std::abs(dx) <= goto_tol_mm_ && std::abs(dy) <= goto_tol_mm_) {
          reached = true;
          break;
        }
      }
      std::this_thread::sleep_for(50ms);
    }
    if (!reached) {
      res->success = false;
      res->message = "XY arrival timeout";
      res->x = s->x;
      res->y = s->y;
      RCLCPP_WARN(get_logger(),
        "goto %s timed out before XY arrival", req->name.c_str());
      return;
    }

    // ----- 3) 안정화 -----
    std::this_thread::sleep_for(
      std::chrono::duration<double>(goto_settle_s_));

    res->success = true;
    res->message = "arrived at " + req->name;
    res->x = s->x;
    res->y = s->y;
  }

  void on_list(
    const std::shared_ptr<pi::srv::ListSections::Request>,
    std::shared_ptr<pi::srv::ListSections::Response> res)
  {
    for (const auto & s : store_.all()) {
      pi::msg::Section m;
      m.name = s.name;
      m.x = s.x;
      m.y = s.y;
      res->sections.push_back(m);
    }
  }

  void on_set_shelf(
    const std::shared_ptr<pi::srv::SetShelf::Request> req,
    std::shared_ptr<pi::srv::SetShelf::Response> res)
  {
    if (req->width <= 0 || req->height <= 0) {
      res->success = false;
      res->message = "width/height must be positive";
      return;
    }
    store_.set_shelf(req->width, req->height);
    res->success = true;
    res->message = "shelf set";
    maybe_save();
    RCLCPP_INFO(
      get_logger(), "shelf set to %.1f x %.1f mm",
      req->width, req->height);
  }

  void on_save(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = store_.save(config_path_);
    res->success = ok;
    res->message = ok ? "saved" : "save failed";
  }

  void on_reload(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = store_.load(config_path_);
    res->success = ok;
    res->message = ok ? "reloaded" : "reload failed";
  }

  std::string config_path_;
  bool autosave_{true};
  SectionStore store_;

  // goto 시퀀스 파라미터
  double goto_tol_mm_{1.0};
  double goto_settle_s_{2.0};
  double goto_timeout_s_{60.0};

  // /plotter/state 캐시 (atomic — state 콜백과 goto 콜백이 다른 스레드)
  std::atomic<double> current_x_{0.0};
  std::atomic<double> current_y_{0.0};
  std::atomic<bool> state_received_{false};

  rclcpp::Publisher<geometry_msgs::msg::Point>::SharedPtr cmd_pub_;
  rclcpp::Subscription<geometry_msgs::msg::PointStamped>::SharedPtr state_sub_;
  rclcpp::Service<pi::srv::AddSection>::SharedPtr add_srv_;
  rclcpp::Service<pi::srv::RemoveSection>::SharedPtr remove_srv_;
  rclcpp::Service<pi::srv::GotoSection>::SharedPtr goto_srv_;
  rclcpp::Service<pi::srv::ListSections>::SharedPtr list_srv_;
  rclcpp::Service<pi::srv::SetShelf>::SharedPtr set_shelf_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr save_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr reload_srv_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  // goto 시퀀스가 콜백 안에서 sleep + state 폴링하므로
  // state subscription과 service 콜백이 별도 스레드에서 돌아야 함.
  auto node = std::make_shared<PlotterSectionNode>();
  rclcpp::executors::MultiThreadedExecutor exec;
  exec.add_node(node);
  exec.spin();
  rclcpp::shutdown();
  return 0;
}
