#pragma once

#include <cstdint>
#include <string>
#include <vector>

#include "rclcpp/logger.hpp"

namespace plotter_motor
{

class CanInterface
{
public:
  virtual ~CanInterface() = default;
  virtual bool open(const std::string & iface) = 0;
  virtual bool send(uint32_t can_id, const std::vector<uint8_t> & data) = 0;
  virtual void close() = 0;
};

class DryRunCan : public CanInterface
{
public:
  explicit DryRunCan(rclcpp::Logger logger);
  bool open(const std::string & iface) override;
  bool send(uint32_t can_id, const std::vector<uint8_t> & data) override;
  void close() override;

private:
  rclcpp::Logger logger_;
};

class SocketCan : public CanInterface
{
public:
  explicit SocketCan(rclcpp::Logger logger);
  ~SocketCan() override;
  bool open(const std::string & iface) override;
  bool send(uint32_t can_id, const std::vector<uint8_t> & data) override;
  void close() override;

private:
  rclcpp::Logger logger_;
  int fd_{-1};
};

}  // namespace plotter_motor
