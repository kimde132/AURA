cmake_minimum_required(VERSION 3.8)
project(plotter_ai_depth)

find_package(ament_cmake REQUIRED)

install(PROGRAMS
  scripts/snap_depth.py
  scripts/snap_depth_node.py
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY launch
  DESTINATION share/${PROJECT_NAME}
  OPTIONAL
)

ament_package()
