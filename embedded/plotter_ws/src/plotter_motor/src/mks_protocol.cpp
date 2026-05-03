#include "plotter_motor/mks_protocol.hpp"

namespace plotter_motor::mks
{

uint8_t checksum(uint32_t can_id, const std::vector<uint8_t> & bytes)
{
  uint32_t s = (can_id & 0xFF);
  for (auto b : bytes) {
    s += b;
  }
  return static_cast<uint8_t>(s & 0xFF);
}

static std::vector<uint8_t> finalize(uint32_t can_id, std::vector<uint8_t> body)
{
  body.push_back(checksum(can_id, body));
  return body;
}

std::vector<uint8_t> build_run_relative(
  uint32_t can_id, bool dir_positive, uint16_t speed, uint8_t accel, uint32_t pulses)
{
  std::vector<uint8_t> b;
  b.reserve(8);
  b.push_back(CMD_RUN_POSITION_RELATIVE);
  uint8_t dir_speed_hi = ((dir_positive ? 0x00 : 0x80) | ((speed >> 8) & 0x0F));
  b.push_back(dir_speed_hi);
  b.push_back(static_cast<uint8_t>(speed & 0xFF));
  b.push_back(accel);
  b.push_back(static_cast<uint8_t>((pulses >> 16) & 0xFF));
  b.push_back(static_cast<uint8_t>((pulses >> 8) & 0xFF));
  b.push_back(static_cast<uint8_t>(pulses & 0xFF));
  return finalize(can_id, std::move(b));
}

std::vector<uint8_t> build_run_absolute(
  uint32_t can_id, uint16_t speed, uint8_t accel, int32_t target_pulses)
{
  std::vector<uint8_t> b;
  b.reserve(8);
  b.push_back(CMD_RUN_POSITION_ABSOLUTE);
  b.push_back(static_cast<uint8_t>((speed >> 8) & 0x0F));
  b.push_back(static_cast<uint8_t>(speed & 0xFF));
  b.push_back(accel);
  uint32_t up = static_cast<uint32_t>(target_pulses);
  b.push_back(static_cast<uint8_t>((up >> 16) & 0xFF));
  b.push_back(static_cast<uint8_t>((up >> 8) & 0xFF));
  b.push_back(static_cast<uint8_t>(up & 0xFF));
  return finalize(can_id, std::move(b));
}

std::vector<uint8_t> build_stop(uint32_t can_id)
{
  std::vector<uint8_t> b{CMD_STOP};
  return finalize(can_id, std::move(b));
}

std::vector<uint8_t> build_read_encoder(uint32_t can_id)
{
  std::vector<uint8_t> b{CMD_READ_ENCODER};
  return finalize(can_id, std::move(b));
}

}  // namespace plotter_motor::mks
