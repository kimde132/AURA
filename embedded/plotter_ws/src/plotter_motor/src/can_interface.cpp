#include "plotter_motor/can_interface.hpp"

#include <cerrno>
#include <cstdio>
#include <cstring>
#include <linux/can.h>
#include <linux/can/raw.h>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>

#include "rclcpp/rclcpp.hpp"

namespace plotter_motor
{

static std::string hex_dump(uint32_t id, const std::vector<uint8_t> & data)
{
  char buf[256];
  int n = std::snprintf(buf, sizeof(buf), "id=0x%X dlc=%zu data=", id, data.size());
  for (auto b : data) {
    n += std::snprintf(buf + n, sizeof(buf) - n, " %02X", b);
  }
  return std::string(buf);
}

DryRunCan::DryRunCan(rclcpp::Logger logger)
: logger_(logger) {}

bool DryRunCan::open(const std::string & iface)
{
  RCLCPP_INFO(logger_, "DryRunCan: pretend-open %s", iface.c_str());
  return true;
}

bool DryRunCan::send(uint32_t can_id, const std::vector<uint8_t> & data)
{
  RCLCPP_INFO(logger_, "[DRYRUN] CAN tx %s", hex_dump(can_id, data).c_str());
  return true;
}

void DryRunCan::close() {}

SocketCan::SocketCan(rclcpp::Logger logger)
: logger_(logger) {}

SocketCan::~SocketCan() { close(); }

bool SocketCan::open(const std::string & iface)
{
  fd_ = ::socket(PF_CAN, SOCK_RAW, CAN_RAW);
  if (fd_ < 0) {
    RCLCPP_ERROR(logger_, "socket(PF_CAN) failed: %s", std::strerror(errno));
    return false;
  }
  struct ifreq ifr {};
  std::strncpy(ifr.ifr_name, iface.c_str(), IFNAMSIZ - 1);
  if (::ioctl(fd_, SIOCGIFINDEX, &ifr) < 0) {
    RCLCPP_ERROR(logger_, "ioctl SIOCGIFINDEX %s failed: %s", iface.c_str(), std::strerror(errno));
    ::close(fd_);
    fd_ = -1;
    return false;
  }
  struct sockaddr_can addr {};
  addr.can_family = AF_CAN;
  addr.can_ifindex = ifr.ifr_ifindex;
  if (::bind(fd_, reinterpret_cast<struct sockaddr *>(&addr), sizeof(addr)) < 0) {
    RCLCPP_ERROR(logger_, "bind %s failed: %s", iface.c_str(), std::strerror(errno));
    ::close(fd_);
    fd_ = -1;
    return false;
  }
  RCLCPP_INFO(logger_, "SocketCan opened on %s", iface.c_str());
  return true;
}

bool SocketCan::send(uint32_t can_id, const std::vector<uint8_t> & data)
{
  if (fd_ < 0) {
    RCLCPP_ERROR(logger_, "SocketCan not open");
    return false;
  }
  if (data.size() > 8) {
    RCLCPP_ERROR(logger_, "CAN frame data >8 bytes (%zu)", data.size());
    return false;
  }
  struct can_frame frame {};
  frame.can_id = can_id;
  frame.can_dlc = static_cast<__u8>(data.size());
  std::memcpy(frame.data, data.data(), data.size());
  ssize_t n = ::write(fd_, &frame, sizeof(frame));
  if (n != static_cast<ssize_t>(sizeof(frame))) {
    RCLCPP_ERROR(logger_, "CAN write failed: %s", std::strerror(errno));
    return false;
  }
  return true;
}

void SocketCan::close()
{
  if (fd_ >= 0) {
    ::close(fd_);
    fd_ = -1;
  }
}

}  // namespace plotter_motor
