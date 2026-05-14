cmake_minimum_required(VERSION 3.8)
project(plotter_mqtt)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(plotter_section_interfaces REQUIRED)

# ===== libmosquitto (외부 MQTT 브로커 통신) =====
find_path(MOSQUITTO_INCLUDE_DIR mosquitto.h)
find_library(MOSQUITTO_LIBRARY mosquitto)
if(NOT MOSQUITTO_INCLUDE_DIR OR NOT MOSQUITTO_LIBRARY)
  message(FATAL_ERROR
    "libmosquitto not found. Install with: sudo apt install libmosquitto-dev")
endif()

# ===== nlohmann_json (헤더 전용) =====
# Ubuntu 22.04: sudo apt install nlohmann-json3-dev
find_path(NLOHMANN_JSON_INCLUDE_DIR nlohmann/json.hpp)
if(NOT NLOHMANN_JSON_INCLUDE_DIR)
  message(FATAL_ERROR
    "nlohmann/json.hpp not found. Install with: sudo apt install nlohmann-json3-dev")
endif()

# ============================================================
#  plotter_mqtt_node — 단순 양방향 브리지 (cmd <-> status/res)
# ============================================================
add_executable(plotter_mqtt_node src/plotter_mqtt_node.cpp)
target_include_directories(plotter_mqtt_node PRIVATE ${MOSQUITTO_INCLUDE_DIR})
target_link_libraries(plotter_mqtt_node ${MOSQUITTO_LIBRARY})
ament_target_dependencies(plotter_mqtt_node rclcpp std_msgs)

# ============================================================
#  plotter_mqtt_router_node — JSON 액션 디스패처
# ============================================================
add_executable(plotter_mqtt_router_node src/plotter_mqtt_router_node.cpp)
target_include_directories(plotter_mqtt_router_node
  PRIVATE ${NLOHMANN_JSON_INCLUDE_DIR})
ament_target_dependencies(plotter_mqtt_router_node
  rclcpp std_msgs std_srvs geometry_msgs plotter_section_interfaces)

install(TARGETS
  plotter_mqtt_node
  plotter_mqtt_router_node
  DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  OPTIONAL)

ament_package()
