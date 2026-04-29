cmake_minimum_required(VERSION 3.8)
project(plotter_mqtt)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)

find_path(MOSQUITTO_INCLUDE_DIR mosquitto.h)
find_library(MOSQUITTO_LIBRARY mosquitto)

if(NOT MOSQUITTO_INCLUDE_DIR OR NOT MOSQUITTO_LIBRARY)
  message(FATAL_ERROR "libmosquitto not found. Install with: sudo apt install libmosquitto-dev")
endif()

add_executable(plotter_mqtt_node src/plotter_mqtt_node.cpp)
target_include_directories(plotter_mqtt_node PRIVATE ${MOSQUITTO_INCLUDE_DIR})
target_link_libraries(plotter_mqtt_node ${MOSQUITTO_LIBRARY})
ament_target_dependencies(plotter_mqtt_node rclcpp std_msgs)

install(TARGETS
  plotter_mqtt_node
  DESTINATION lib/${PROJECT_NAME})

ament_package()
