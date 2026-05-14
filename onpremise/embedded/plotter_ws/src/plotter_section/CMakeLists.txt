cmake_minimum_required(VERSION 3.8)
project(plotter_section)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(std_msgs REQUIRED)
find_package(std_srvs REQUIRED)
find_package(plotter_section_interfaces REQUIRED)
find_package(yaml-cpp REQUIRED)

add_executable(plotter_section_node
  src/plotter_section_node.cpp
  src/section_store.cpp
)
target_include_directories(plotter_section_node PRIVATE include)
ament_target_dependencies(plotter_section_node
  rclcpp geometry_msgs std_msgs std_srvs plotter_section_interfaces)
target_link_libraries(plotter_section_node yaml-cpp)

install(TARGETS plotter_section_node
  DESTINATION lib/${PROJECT_NAME})

install(DIRECTORY config launch
  DESTINATION share/${PROJECT_NAME})

ament_package()
