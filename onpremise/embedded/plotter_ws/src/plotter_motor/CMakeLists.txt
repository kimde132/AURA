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
  src/esp_serial_zservo.cpp
  src/corexy_controller.cpp
)
target_include_directories(plotter_motor_node PRIVATE include)
ament_target_dependencies(plotter_motor_node
  rclcpp std_msgs std_srvs geometry_msgs)
target_link_libraries(plotter_motor_node yaml-cpp)

install(TARGETS plotter_motor_node
  DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY config launch
  DESTINATION share/${PROJECT_NAME})

ament_package()
