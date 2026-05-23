#include "plotter_motor/esp_serial_client.hpp"

#include <fcntl.h>
#include <termios.h>
#include <unistd.h>
#include <sys/ioctl.h>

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

  // non-blocking reads — reader_loop 가 in_waiting 폴링.
  tty.c_cc[VMIN] = 0;
  tty.c_cc[VTIME] = 0;

  if (tcsetattr(fd_, TCSANOW, &tty) != 0) {
    RCLCPP_ERROR(logger_, "tcsetattr failed: %s", std::strerror(errno));
    ::close(fd_);
    fd_ = -1;
    return false;
  }

  // ESP32 부팅 + USB-Serial 안정화 대기 (펌웨어 v5 자동 호밍은 ~7초 더 필요하나
  // 그건 호출자가 별도 sleep 으로 처리. 여기서는 부트로더 안정화만).
  std::this_thread::sleep_for(std::chrono::milliseconds(2000));
  tcflush(fd_, TCIOFLUSH);

  // reader thread 시작.
  reader_running_ = true;
  reader_thread_ = std::thread(&EspSerialClient::reader_loop, this);

  RCLCPP_INFO(logger_, "EspSerialClient opened %s @ %d", device.c_str(), baud);
  return true;
}

void EspSerialClient::close()
{
  reader_running_ = false;
  queue_cv_.notify_all();
  if (reader_thread_.joinable()) reader_thread_.join();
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

// "OK Z_*", "INFO Z_*", "ERR_Z*" 형식 라인 식별.
// 통합 펌웨어(motor_servo_bridge_dm542_v5) 에서 Z 측 응답에 Z_ / ERR_Z prefix 통일.
bool EspSerialClient::is_z_prefix_line(const std::string & line)
{
  return line.rfind("OK Z_", 0) == 0 ||
         line.rfind("INFO Z_", 0) == 0 ||
         line.rfind("ERR_Z", 0) == 0;
}

// XY 리미트 스위치 이벤트 / 응답 라인 식별.
//   "EVT LIMIT_HIT axis=X-"   (mid-motion 트리거, 펌웨어 ISR push)
//   "EVT LIMIT_CLEAR axis=X-" (트리거 해제 edge)
//   "OK LIMITS x=0 y=0"       (LIMITS_INFO 쿼리 응답)
//   "ERR LIMIT_WIRING ..."    (부팅 sanity check 실패)
bool EspSerialClient::is_limit_prefix_line(const std::string & line)
{
  return line.rfind("EVT LIMIT_", 0) == 0 ||
         line.rfind("OK LIMITS", 0) == 0 ||
         line.rfind("ERR LIMIT_", 0) == 0;
}

void EspSerialClient::reader_loop()
{
  using namespace std::chrono_literals;
  std::string buf;
  while (reader_running_.load()) {
    if (fd_ < 0) { std::this_thread::sleep_for(50ms); continue; }

    int n_waiting = 0;
    if (ioctl(fd_, FIONREAD, &n_waiting) < 0) {
      std::this_thread::sleep_for(20ms);
      continue;
    }
    if (n_waiting <= 0) {
      std::this_thread::sleep_for(10ms);
      continue;
    }

    char tmp[256];
    int to_read = n_waiting > static_cast<int>(sizeof(tmp))
                  ? static_cast<int>(sizeof(tmp)) : n_waiting;
    ssize_t got = ::read(fd_, tmp, to_read);
    if (got <= 0) continue;
    buf.append(tmp, static_cast<size_t>(got));

    while (true) {
      auto nl = buf.find('\n');
      if (nl == std::string::npos) break;
      std::string line = buf.substr(0, nl);
      buf.erase(0, nl + 1);
      if (!line.empty() && line.back() == '\r') line.pop_back();
      if (line.empty()) continue;

      // prefix 라우팅: Z 라인 → z_callback, LIMIT 라인 → limit_callback,
      // 그 외 → XY 응답 큐.
      if (is_z_prefix_line(line)) {
        if (z_callback_) z_callback_(line);
      } else if (is_limit_prefix_line(line)) {
        if (limit_callback_) limit_callback_(line);
      } else {
        {
          std::lock_guard<std::mutex> lock(queue_mutex_);
          line_queue_.push(line);
        }
        queue_cv_.notify_one();
      }
    }
  }
}

bool EspSerialClient::send_command(const std::string & cmd,
                                   std::string & response, int timeout_ms)
{
  std::lock_guard<std::mutex> write_lock(write_mutex_);
  if (fd_ < 0) {
    response = "ERR not_open";
    return false;
  }

  // 이전 stale 라인 폐기 (이전 명령 후 도착한 부팅 메시지 등).
  {
    std::lock_guard<std::mutex> lock(queue_mutex_);
    while (!line_queue_.empty()) line_queue_.pop();
  }

  if (!write_line(cmd)) {
    response = "ERR write_fail";
    return false;
  }

  auto deadline = std::chrono::steady_clock::now() +
                  std::chrono::milliseconds(timeout_ms);
  while (true) {
    std::unique_lock<std::mutex> lock(queue_mutex_);
    if (line_queue_.empty()) {
      if (queue_cv_.wait_until(lock, deadline) == std::cv_status::timeout) {
        response = "ERR timeout";
        return false;
      }
    }
    if (line_queue_.empty()) continue;
    std::string line = line_queue_.front();
    line_queue_.pop();
    lock.unlock();

    if (line.rfind("OK", 0) == 0) {
      response = line;
      return true;
    }
    if (line.rfind("ERR", 0) == 0) {
      response = line;
      return false;
    }
    RCLCPP_DEBUG(logger_, "[esp absorb] %s", line.c_str());
  }
}

bool EspSerialClient::send_no_reply(const std::string & cmd)
{
  std::lock_guard<std::mutex> lock(write_mutex_);
  if (fd_ < 0) return false;
  return write_line(cmd);
}

}  // namespace plotter_motor
