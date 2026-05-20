cmake_minimum_required(VERSION 3.8)
project(plotter_motor)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(yaml-cpp REQUIRED)

add_executable(plotter_motor_node
  src/plotter_motor_node.cpp
  src/esp_serial_client.cpp
  src/esp_serial_motor.cpp
  src/corexy_controller.cpp
)
target_include_directories(plotter_motor_node PRIVATE include)
ament_target_dependencies(plotter_motor_node
  rclcpp std_srvs geometry_msgs)
target_link_libraries(plotter_motor_node yaml-cpp)

install(TARGETS plotter_motor_node
  DESTINATION lib/${PROJECT_NAME})

# ===========================================================
#  z_servo_node — Z 서보 (MG996R CR) MQTT ↔ ESP32 시리얼 브리지.
#  명세: docs/mqtt_z_api.md. 동료의 plotter_motor_node 와 별도 노드.
# ===========================================================

find_path(MOSQUITTO_INCLUDE_DIR mosquitto.h)
find_library(MOSQUITTO_LIBRARY mosquitto)
if(NOT MOSQUITTO_INCLUDE_DIR OR NOT MOSQUITTO_LIBRARY)
  message(FATAL_ERROR
    "libmosquitto not found. Install with: sudo apt install libmosquitto-dev")
endif()

find_path(NLOHMANN_JSON_INCLUDE_DIR nlohmann/json.hpp)
if(NOT NLOHMANN_JSON_INCLUDE_DIR)
  message(FATAL_ERROR
    "nlohmann/json.hpp not found. Install with: sudo apt install nlohmann-json3-dev")
endif()

add_executable(z_servo_node
  src/z_servo_node.cpp
)
target_include_directories(z_servo_node PRIVATE
  include
  ${MOSQUITTO_INCLUDE_DIR}
  ${NLOHMANN_JSON_INCLUDE_DIR}
)
ament_target_dependencies(z_servo_node rclcpp std_msgs)
target_link_libraries(z_servo_node ${MOSQUITTO_LIBRARY})

install(TARGETS z_servo_node
  DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY config launch
  DESTINATION share/${PROJECT_NAME})

ament_package()
