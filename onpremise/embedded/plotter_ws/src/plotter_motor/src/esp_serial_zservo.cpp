#include "plotter_motor/esp_serial_zservo.hpp"

#include <cstdio>

#include "rclcpp/rclcpp.hpp"

namespace plotter_motor
{

EspSerialZServo::EspSerialZServo(EspSerialClient * client,
                                 rclcpp::Logger logger)
: client_(client), logger_(logger) {}

bool EspSerialZServo::attach()
{
  std::string resp;
  return client_->send_command("Z_ATTACH", resp);
}

bool EspSerialZServo::detach()
{
  std::string resp;
  return client_->send_command("Z_DETACH", resp);
}

bool EspSerialZServo::set_rate(double mm_per_s)
{
  std::string resp;
  char cmd[64];
  std::snprintf(cmd, sizeof(cmd), "Z_SET_RATE %.3f", mm_per_s);
  bool ok = client_->send_command(cmd, resp);
  if (!ok) {
    RCLCPP_WARN(logger_, "Z_SET_RATE %.3f failed: %s",
                mm_per_s, resp.c_str());
  }
  return ok;
}

bool EspSerialZServo::move_mm(double delta_mm)
{
  std::string resp;
  char cmd[64];
  std::snprintf(cmd, sizeof(cmd), "Z_MOVE %.3f", delta_mm);
  bool ok = client_->send_command(cmd, resp);
  if (!ok) {
    RCLCPP_WARN(logger_, "Z_MOVE %.3f failed: %s",
                delta_mm, resp.c_str());
  }
  return ok;
}

bool EspSerialZServo::home()
{
  std::string resp;
  return client_->send_command("Z_HOME", resp);
}

bool EspSerialZServo::stop()
{
  std::string resp;
  return client_->send_command("Z_STOP", resp);
}

bool EspSerialZServo::shelf_off()
{
  std::string resp;
  bool ok = client_->send_command("Z_SHELF_OFF", resp);
  if (!ok) {
    RCLCPP_WARN(logger_, "Z_SHELF_OFF failed: %s", resp.c_str());
  }
  return ok;
}

}  // namespace plotter_motor
