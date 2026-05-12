#include <memory>
#include <string>

#include "geometry_msgs/msg/point.hpp"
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

    config_path_ = get_parameter("config_path").as_string();
    autosave_ = get_parameter("autosave").as_bool();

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
    Section s{req->name, req->x, req->y, req->width, req->height};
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
      "add %s: x=%.1f y=%.1f w=%.1f h=%.1f center=(%.1f, %.1f)",
      s.name.c_str(), s.x, s.y, s.width, s.height,
      s.center_x(), s.center_y());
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
    p.x = s->center_x();
    p.y = s->center_y();
    p.z = 0.0;
    cmd_pub_->publish(p);
    res->success = true;
    res->message = "going to " + req->name;
    res->center_x = p.x;
    res->center_y = p.y;
    RCLCPP_INFO(
      get_logger(), "goto %s -> (%.1f, %.1f)",
      req->name.c_str(), p.x, p.y);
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
      m.width = s.width;
      m.height = s.height;
      m.center_x = s.center_x();
      m.center_y = s.center_y();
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

  rclcpp::Publisher<geometry_msgs::msg::Point>::SharedPtr cmd_pub_;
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
  rclcpp::spin(std::make_shared<PlotterSectionNode>());
  rclcpp::shutdown();
  return 0;
}
