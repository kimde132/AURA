#include "plotter_motor/corexy_controller.hpp"

#include <cmath>
#include <utility>

#include "rclcpp/rclcpp.hpp"

namespace plotter_motor
{

CoreXYController::CoreXYController(EspSerialMotor * motor_a,
                                   EspSerialMotor * motor_b,
                                   CoreXYConfig cfg, rclcpp::Logger logger)
: motor_a_(motor_a), motor_b_(motor_b), cfg_(std::move(cfg)), logger_(logger)
{
  // 하드웨어 보호 락. cfg.default_speed가 다른 값으로 들어와도 무조건 덮어쓴다.
  if (cfg_.default_speed != HARD_SPEED_RPM) {
    RCLCPP_WARN(logger_,
      "CoreXY default_speed=%u 요청을 무시하고 HARD_SPEED_RPM=%u로 고정",
      cfg_.default_speed, HARD_SPEED_RPM);
    cfg_.default_speed = HARD_SPEED_RPM;
  }
}

bool CoreXYController::enable_all()
{
  // ENABLE은 펌웨어상 글로벌 → motor_a를 통해 한 번만
  return motor_a_->enable();
}

bool CoreXYController::disable_all()
{
  return motor_a_->disable();
}

bool CoreXYController::stop_all()
{
  bool ok_a = motor_a_->stop();
  bool ok_b = motor_b_->stop();
  return ok_a && ok_b;
}

void CoreXYController::mm_to_pulses(double x_mm, double y_mm,
                                    int32_t & a_pulses,
                                    int32_t & b_pulses) const
{
  // CoreXY 좌표 변환
  double a_mm = cfg_.sign_x_a * x_mm + cfg_.sign_y_a * y_mm;
  double b_mm = cfg_.sign_x_b * x_mm + cfg_.sign_y_b * y_mm;

  // mm → 펄스
  double pulses_per_mm = static_cast<double>(cfg_.steps_per_rev) / cfg_.mm_per_rev;
  a_pulses = static_cast<int32_t>(std::lround(a_mm * pulses_per_mm));
  b_pulses = static_cast<int32_t>(std::lround(b_mm * pulses_per_mm));
}

void CoreXYController::encoder_to_xy_mm(int64_t enc_a, int64_t enc_b,
                                        double & x_mm, double & y_mm) const
{
  // 인코더 → mm
  double mm_per_enc = cfg_.mm_per_rev / static_cast<double>(cfg_.encoder_per_rev);
  double a_mm = static_cast<double>(enc_a) * mm_per_enc;
  double b_mm = static_cast<double>(enc_b) * mm_per_enc;

  // 역변환 (선형 시스템 풀기):
  //   [sx_a sy_a] [x]   [a_mm]
  //   [sx_b sy_b] [y] = [b_mm]
  double det = static_cast<double>(cfg_.sign_x_a * cfg_.sign_y_b
                                  - cfg_.sign_y_a * cfg_.sign_x_b);
  if (std::abs(det) < 1e-9) {
    RCLCPP_WARN_ONCE(logger_,
      "CoreXY signs are degenerate (det=0). Check yaml config.");
    x_mm = 0.0;
    y_mm = 0.0;
    return;
  }
  x_mm = (cfg_.sign_y_b * a_mm - cfg_.sign_y_a * b_mm) / det;
  y_mm = (-cfg_.sign_x_b * a_mm + cfg_.sign_x_a * b_mm) / det;
}

bool CoreXYController::move_to_xy_mm(double x_mm, double y_mm)
{
  int32_t a_pulses = 0, b_pulses = 0;
  mm_to_pulses(x_mm, y_mm, a_pulses, b_pulses);

  RCLCPP_INFO(logger_,
    "CoreXY move (%.2f, %.2f) mm -> A=%d, B=%d pulses",
    x_mm, y_mm, a_pulses, b_pulses);

  // 두 모터 명령은 거의 동시에 보내야 함 (CoreXY는 동기 운동 필수).
  // motor_bridge 펌웨어가 명령 직후 OK 응답을 보내므로 큰 지연 없음.
  // 속도는 cfg_.default_speed가 아니라 컴파일타임 상수 HARD_SPEED_RPM을 직접 사용
  // (cfg가 어디선가 우회 수정되어도 모터에 닿는 속도는 변하지 않도록 이중 방어).
  bool ok_a = motor_a_->move_to_pulses(a_pulses, HARD_SPEED_RPM,
                                       cfg_.default_accel);
  bool ok_b = motor_b_->move_to_pulses(b_pulses, HARD_SPEED_RPM,
                                       cfg_.default_accel);
  return ok_a && ok_b;
}

bool CoreXYController::home_xy()
{
  bool ok_a = motor_a_->home();
  bool ok_b = motor_b_->home();
  return ok_a && ok_b;
}

bool CoreXYController::read_xy_mm(double & x_mm, double & y_mm)
{
  int64_t enc_a = 0, enc_b = 0;
  if (!motor_a_->read_position_encoder(enc_a)) return false;
  if (!motor_b_->read_position_encoder(enc_b)) return false;
  encoder_to_xy_mm(enc_a, enc_b, x_mm, y_mm);
  return true;
}

}  // namespace plotter_motor
