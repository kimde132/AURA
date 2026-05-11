#include "plotter_motor/esp_serial_client.hpp"

#include <fcntl.h>
#include <termios.h>
#include <unistd.h>

#include <cerrno>
#include <chrono>
#include <cstring>
#include <thread>

#include "rclcpp/rclcpp.hpp"

namespace plotter_motor
{

EspSerialClient::EspSerialClient(rclcpp::Logger logger)
: logger_(logger) {}

EspSerialClient::~EspSerialClient() { close(); }

bool EspSerialClient::open(const std::string & device, int baud)
{
  fd_ = ::open(device.c_str(), O_RDWR | O_NOCTTY | O_SYNC);
  if (fd_ < 0) {
    RCLCPP_ERROR(logger_, "open(%s) failed: %s", device.c_str(),
                 std::strerror(errno));
    return false;
  }

  struct termios tty;
  if (tcgetattr(fd_, &tty) != 0) {
    RCLCPP_ERROR(logger_, "tcgetattr failed: %s", std::strerror(errno));
    ::close(fd_);
    fd_ = -1;
    return false;
  }

  speed_t spd = B115200;
  switch (baud) {
    case 9600:   spd = B9600;   break;
    case 19200:  spd = B19200;  break;
    case 38400:  spd = B38400;  break;
    case 57600:  spd = B57600;  break;
    case 115200: spd = B115200; break;
    case 230400: spd = B230400; break;
    case 460800: spd = B460800; break;
    case 921600: spd = B921600; break;
    default:
      RCLCPP_ERROR(logger_, "unsupported baud %d", baud);
      ::close(fd_);
      fd_ = -1;
      return false;
  }
  cfsetispeed(&tty, spd);
  cfsetospeed(&tty, spd);

  // 8N1, no flow control, raw mode
  tty.c_cflag = (tty.c_cflag & ~CSIZE) | CS8;
  tty.c_cflag |= CLOCAL | CREAD;
  tty.c_cflag &= ~(PARENB | PARODD);
  tty.c_cflag &= ~CSTOPB;
  tty.c_cflag &= ~CRTSCTS;
  tty.c_lflag &= ~(ICANON | ECHO | ECHOE | ISIG);
  tty.c_iflag &= ~(IXON | IXOFF | IXANY);
  tty.c_iflag &= ~(IGNBRK | BRKINT | PARMRK | ISTRIP | INLCR | IGNCR | ICRNL);
  tty.c_oflag &= ~OPOST;

  // non-blocking reads (poll loop으로 timeout 처리)
  tty.c_cc[VMIN] = 0;
  tty.c_cc[VTIME] = 0;

  if (tcsetattr(fd_, TCSANOW, &tty) != 0) {
    RCLCPP_ERROR(logger_, "tcsetattr failed: %s", std::strerror(errno));
    ::close(fd_);
    fd_ = -1;
    return false;
  }

  // ESP32 부팅 + USB-Serial 안정화 대기
  std::this_thread::sleep_for(std::chrono::milliseconds(2000));
  // 부팅 메시지(READY, HELP 등) 비우기
  tcflush(fd_, TCIOFLUSH);
  rx_buffer_.clear();

  RCLCPP_INFO(logger_, "EspSerialClient opened %s @ %d", device.c_str(), baud);
  return true;
}

void EspSerialClient::close()
{
  if (fd_ >= 0) {
    ::close(fd_);
    fd_ = -1;
  }
}

bool EspSerialClient::write_line(const std::string & line)
{
  std::string buf = line;
  if (buf.empty() || buf.back() != '\n') buf += '\n';
  ssize_t n = ::write(fd_, buf.data(), buf.size());
  if (n != static_cast<ssize_t>(buf.size())) {
    RCLCPP_ERROR(logger_, "serial write failed: %s", std::strerror(errno));
    return false;
  }
  return true;
}

bool EspSerialClient::read_line(std::string & line, int timeout_ms)
{
  auto start = std::chrono::steady_clock::now();
  while (true) {
    auto pos = rx_buffer_.find('\n');
    if (pos != std::string::npos) {
      line = rx_buffer_.substr(0, pos);
      if (!line.empty() && line.back() == '\r') line.pop_back();
      rx_buffer_.erase(0, pos + 1);
      return true;
    }

    auto now = std::chrono::steady_clock::now();
    int elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
                    now - start).count();
    if (elapsed >= timeout_ms) return false;

    char buf[256];
    ssize_t n = ::read(fd_, buf, sizeof(buf));
    if (n > 0) {
      rx_buffer_.append(buf, n);
    } else if (n < 0 && errno != EAGAIN && errno != EWOULDBLOCK) {
      RCLCPP_ERROR(logger_, "serial read err: %s", std::strerror(errno));
      return false;
    } else {
      // n == 0 (no data) 또는 EAGAIN: 5ms 쉬고 재시도
      std::this_thread::sleep_for(std::chrono::milliseconds(5));
    }
  }
}

bool EspSerialClient::send_command(const std::string & cmd,
                                   std::string & response, int timeout_ms)
{
  std::lock_guard<std::mutex> lock(mutex_);
  if (fd_ < 0) {
    response = "ERR not_open";
    return false;
  }

  if (!write_line(cmd)) {
    response = "ERR write_fail";
    return false;
  }

  auto start = std::chrono::steady_clock::now();
  while (true) {
    auto now = std::chrono::steady_clock::now();
    int elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(
                    now - start).count();
    int remaining = timeout_ms - elapsed;
    if (remaining <= 0) {
      response = "ERR timeout";
      return false;
    }

    std::string line;
    if (!read_line(line, remaining)) {
      response = "ERR timeout";
      return false;
    }

    // OK/ERR 시작 줄을 응답으로 처리. 그 외는 로깅 후 계속 대기.
    if (line.rfind("OK", 0) == 0) {
      response = line;
      return true;
    }
    if (line.rfind("ERR", 0) == 0) {
      response = line;
      return false;
    }
    RCLCPP_DEBUG(logger_, "[esp] %s", line.c_str());
  }
}

bool EspSerialClient::send_no_reply(const std::string & cmd)
{
  std::lock_guard<std::mutex> lock(mutex_);
  if (fd_ < 0) return false;
  return write_line(cmd);
}

}  // namespace plotter_motor
