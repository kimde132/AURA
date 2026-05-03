#include <chrono>
#include <memory>
#include <stdexcept>
#include <string>

#include "geometry_msgs/msg/point.hpp"
#include "geometry_msgs/msg/point_stamped.hpp"
#include "rclcpp/rclcpp.hpp"
#include "std_srvs/srv/trigger.hpp"

#include "plotter_motor/axis_controller.hpp"
#include "plotter_motor/can_interface.hpp"

using namespace plotter_motor;
using namespace std::chrono_literals;

class PlotterMotorNode : public rclcpp::Node
{
public:
  PlotterMotorNode()
  : Node("plotter_motor_node")
  {
    declare_parameter<bool>("dry_run", true);
    declare_parameter<std::string>("can_interface", "can0");
    declare_parameter<double>("shelf.width", 800.0);
    declare_parameter<double>("shelf.height", 600.0);

    declare_axis_params("axis_x", 1);
    declare_axis_params("axis_y", 2);

    bool dry = get_parameter("dry_run").as_bool();
    std::string iface = get_parameter("can_interface").as_string();
    shelf_w_ = get_parameter("shelf.width").as_double();
    shelf_h_ = get_parameter("shelf.height").as_double();

    if (dry) {
      can_ = std::make_shared<DryRunCan>(get_logger());
      RCLCPP_WARN(get_logger(), "DRY-RUN mode: no real CAN frames sent");
    } else {
      can_ = std::make_shared<SocketCan>(get_logger());
    }
    if (!can_->open(iface)) {
      throw std::runtime_error("CAN open failed");
    }

    axis_x_ = std::make_unique<AxisController>("X", load_axis("axis_x"), can_, get_logger());
    axis_y_ = std::make_unique<AxisController>("Y", load_axis("axis_y"), can_, get_logger());

    cmd_xy_sub_ = create_subscription<geometry_msgs::msg::Point>(
      "/plotter/cmd_xy", 10,
      std::bind(&PlotterMotorNode::on_cmd_xy, this, std::placeholders::_1));

    home_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/home",
      std::bind(&PlotterMotorNode::on_home, this,
                std::placeholders::_1, std::placeholders::_2));

    stop_srv_ = create_service<std_srvs::srv::Trigger>(
      "/plotter/stop",
      std::bind(&PlotterMotorNode::on_stop, this,
                std::placeholders::_1, std::placeholders::_2));

    state_pub_ = create_publisher<geometry_msgs::msg::PointStamped>("/plotter/state", 10);
    state_timer_ = create_wall_timer(200ms, std::bind(&PlotterMotorNode::publish_state, this));

    RCLCPP_INFO(
      get_logger(), "plotter_motor_node ready (shelf=%.1fx%.1f mm, dry_run=%s)",
      shelf_w_, shelf_h_, dry ? "true" : "false");
  }

private:
  void declare_axis_params(const std::string & ns, int default_can_id)
  {
    declare_parameter<int>(ns + ".can_id", default_can_id);
    declare_parameter<double>(ns + ".mm_per_rev", 40.0);
    declare_parameter<int>(ns + ".steps_per_rev", 3200);
    declare_parameter<int>(ns + ".default_speed", 500);
    declare_parameter<int>(ns + ".default_accel", 2);
    declare_parameter<bool>(ns + ".invert_direction", false);
  }

  AxisConfig load_axis(const std::string & ns)
  {
    AxisConfig c;
    c.can_id = static_cast<uint8_t>(get_parameter(ns + ".can_id").as_int());
    c.mm_per_rev = get_parameter(ns + ".mm_per_rev").as_double();
    c.steps_per_rev = static_cast<uint32_t>(get_parameter(ns + ".steps_per_rev").as_int());
    c.default_speed = static_cast<uint16_t>(get_parameter(ns + ".default_speed").as_int());
    c.default_accel = static_cast<uint8_t>(get_parameter(ns + ".default_accel").as_int());
    c.invert_direction = get_parameter(ns + ".invert_direction").as_bool();
    return c;
  }

  void on_cmd_xy(const geometry_msgs::msg::Point::SharedPtr msg)
  {
    if (msg->x < 0 || msg->x > shelf_w_ || msg->y < 0 || msg->y > shelf_h_) {
      RCLCPP_WARN(
        get_logger(), "cmd_xy (%.2f, %.2f) outside shelf [0..%.1f, 0..%.1f]",
        msg->x, msg->y, shelf_w_, shelf_h_);
      return;
    }
    axis_x_->move_to_mm(msg->x);
    axis_y_->move_to_mm(msg->y);
  }

  void on_home(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = axis_x_->home() && axis_y_->home();
    res->success = ok;
    res->message = ok ? "homed" : "home failed";
  }

  void on_stop(
    const std::shared_ptr<std_srvs::srv::Trigger::Request>,
    std::shared_ptr<std_srvs::srv::Trigger::Response> res)
  {
    bool ok = axis_x_->stop() && axis_y_->stop();
    res->success = ok;
    res->message = ok ? "stopped" : "stop failed";
  }

  void publish_state()
  {
    geometry_msgs::msg::PointStamped st;
    st.header.stamp = now();
    st.header.frame_id = "shelf";
    st.point.x = axis_x_->current_mm();
    st.point.y = axis_y_->current_mm();
    st.point.z = 0.0;
    state_pub_->publish(st);
  }

  double shelf_w_{0.0};
  double shelf_h_{0.0};
  std::shared_ptr<CanInterface> can_;
  std::unique_ptr<AxisController> axis_x_;
  std::unique_ptr<AxisController> axis_y_;

  rclcpp::Subscription<geometry_msgs::msg::Point>::SharedPtr cmd_xy_sub_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr home_srv_;
  rclcpp::Service<std_srvs::srv::Trigger>::SharedPtr stop_srv_;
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
