#pragma once

#include <cstdint>
#include <memory>
#include <string>

#include "plotter_motor/can_interface.hpp"
#include "rclcpp/logger.hpp"

namespace plotter_motor
{

struct AxisConfig
{
  uint8_t can_id{1};
  double mm_per_rev{40.0};       // GT2 belt + 20T pulley default
  uint32_t steps_per_rev{3200};  // 200 step * 16 microstep default
  uint16_t default_speed{500};
  uint8_t default_accel{2};
  bool invert_direction{false};
};

class AxisController
{
public:
  AxisController(
    const std::string & name, AxisConfig cfg,
    std::shared_ptr<CanInterface> can, rclcpp::Logger logger);

  bool move_to_mm(double target_mm);
  bool move_relative_mm(double delta_mm);
  bool stop();
  bool home();

  double current_mm() const { return steps_to_mm(current_steps_); }
  const std::string & name() const { return name_; }

private:
  int32_t mm_to_steps(double mm) const;
  double steps_to_mm(int32_t steps) const;

  std::string name_;
  AxisConfig cfg_;
  std::shared_ptr<CanInterface> can_;
  rclcpp::Logger logger_;
  int32_t current_steps_{0};
};

}  // namespace plotter_motor
