#pragma once

#include <cstdint>
#include <vector>

// MKS SERVO57D CAN protocol helpers.
// Opcodes are best-effort skeleton — verify against the SERVO57D datasheet
// before sending real frames. Adjust constants here if needed.
namespace plotter_motor::mks
{

constexpr uint8_t CMD_READ_ENCODER          = 0x31;
constexpr uint8_t CMD_READ_STATUS           = 0xF1;
constexpr uint8_t CMD_RUN_SPEED             = 0xF6;
constexpr uint8_t CMD_STOP                  = 0xF7;
constexpr uint8_t CMD_RUN_POSITION_RELATIVE = 0xFD;
constexpr uint8_t CMD_RUN_POSITION_ABSOLUTE = 0xFE;
constexpr uint8_t CMD_SET_ZERO              = 0x84;

// Sum of can_id (low byte) + payload bytes, mod 256.
uint8_t checksum(uint32_t can_id, const std::vector<uint8_t> & bytes);

std::vector<uint8_t> build_run_relative(
  uint32_t can_id, bool dir_positive, uint16_t speed, uint8_t accel, uint32_t pulses);

std::vector<uint8_t> build_run_absolute(
  uint32_t can_id, uint16_t speed, uint8_t accel, int32_t target_pulses);

std::vector<uint8_t> build_stop(uint32_t can_id);

std::vector<uint8_t> build_read_encoder(uint32_t can_id);

}  // namespace plotter_motor::mks
