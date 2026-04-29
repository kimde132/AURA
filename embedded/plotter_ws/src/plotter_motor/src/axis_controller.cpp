#include "plotter_motor/axis_controller.hpp"

#include <cmath>
#include <utility>

#include "plotter_motor/mks_protocol.hpp"
#include "rclcpp/rclcpp.hpp"

namespace plotter_motor
{

AxisController::AxisController(
  const std::string & name, AxisConfig cfg,
  std::shared_ptr<CanInterface> can, rclcpp::Logger logger)
: name_(name), cfg_(std::move(cfg)), can_(std::move(can)), logger_(logger) {}

int32_t AxisController::mm_to_steps(double mm) const
{
  double rev = mm / cfg_.mm_per_rev;
  return static_cast<int32_t>(std::lround(rev * cfg_.steps_per_rev));
}

double AxisController::steps_to_mm(int32_t steps) const
{
  return (static_cast<double>(steps) / cfg_.steps_per_rev) * cfg_.mm_per_rev;
}

bool AxisController::move_to_mm(double target_mm)
{
  int32_t logical_steps = mm_to_steps(target_mm);
  int32_t motor_steps = cfg_.invert_direction ? -logical_steps : logical_steps;
  auto frame = mks::build_run_absolute(
    cfg_.can_id, cfg_.default_speed, cfg_.default_accel, motor_steps);
  if (!can_->send(cfg_.can_id, frame)) {
    return false;
  }
  current_steps_ = logical_steps;
  RCLCPP_INFO(
    logger_, "axis %s -> %.2f mm (%d steps, motor=%d)",
    name_.c_str(), target_mm, logical_steps, motor_steps);
  return true;
}

bool AxisController::move_relative_mm(double delta_mm)
{
  return move_to_mm(current_mm() + delta_mm);
}

bool AxisController::stop()
{
  auto frame = mks::build_stop(cfg_.can_id);
  bool ok = can_->send(cfg_.can_id, frame);
  RCLCPP_INFO(logger_, "axis %s stop %s", name_.c_str(), ok ? "ok" : "fail");
  return ok;
}

bool AxisController::home()
{
  // Soft home for now: zero our internal counter. Real homing requires a limit
  // switch or the SET_ZERO command sequence — wire that up when hardware is in.
  current_steps_ = 0;
  RCLCPP_INFO(logger_, "axis %s soft-home (current=0)", name_.c_str());
  return true;
}

}  // namespace plotter_motor
