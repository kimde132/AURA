#include "plotter_motor/esp_serial_motor.hpp"

#include <cstdio>
#include <sstream>

#include "rclcpp/rclcpp.hpp"

namespace plotter_motor
{

EspSerialMotor::EspSerialMotor(int motor_id, EspSerialClient * client,
                               rclcpp::Logger logger)
: motor_id_(motor_id), client_(client), logger_(logger) {}

bool EspSerialMotor::enable()
{
  std::string resp;
  return client_->send_command("ENABLE", resp);
}

bool EspSerialMotor::disable()
{
  std::string resp;
  return client_->send_command("DISABLE", resp);
}

bool EspSerialMotor::stop()
{
  std::string resp;
  char cmd[16];
  std::snprintf(cmd, sizeof(cmd), "S%d", motor_id_);
  return client_->send_command(cmd, resp);
}

bool EspSerialMotor::home()
{
  std::string resp;
  char cmd[32];
  std::snprintf(cmd, sizeof(cmd), "HOME %d", motor_id_);
  return client_->send_command(cmd, resp);
}

bool EspSerialMotor::move_to_pulses(int32_t pulses, uint16_t speed,
                                    uint8_t accel)
{
  std::string resp;
  char cmd[64];
  std::snprintf(cmd, sizeof(cmd), "MOVE_ABS %d %d %u %u",
                motor_id_, static_cast<int>(pulses),
                static_cast<unsigned>(speed),
                static_cast<unsigned>(accel));
  // 펌웨어가 응답을 즉시 보내므로 timeout 짧아도 됨 (회전 완료까지는 안 기다림)
  bool ok = client_->send_command(cmd, resp, 1500);
  if (!ok) {
    RCLCPP_WARN(logger_, "motor %d MOVE_ABS %d failed: %s",
                motor_id_, static_cast<int>(pulses), resp.c_str());
  }
  return ok;
}

bool EspSerialMotor::read_position_encoder(int64_t & encoder_out)
{
  std::string resp;
  char cmd[32];
  std::snprintf(cmd, sizeof(cmd), "READ_POS %d", motor_id_);
  if (!client_->send_command(cmd, resp, 1000)) {
    RCLCPP_WARN(logger_, "motor %d READ_POS failed: %s",
                motor_id_, resp.c_str());
    return false;
  }

  // 응답 형식: "OK POS <motor> <encoder>"
  std::istringstream iss(resp);
  std::string ok_token, pos_token;
  int parsed_motor = -1;
  long long enc = 0;
  iss >> ok_token >> pos_token >> parsed_motor >> enc;
  if (iss.fail() || ok_token != "OK" || pos_token != "POS" ||
      parsed_motor != motor_id_) {
    RCLCPP_WARN(logger_, "motor %d READ_POS parse fail: '%s'",
                motor_id_, resp.c_str());
    return false;
  }
  encoder_out = static_cast<int64_t>(enc);
  return true;
}

}  // namespace plotter_motor
