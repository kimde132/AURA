cmake_minimum_required(VERSION 3.8)
project(plotter_section_interfaces)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/Section.msg"
  "srv/AddSection.srv"
  "srv/RemoveSection.srv"
  "srv/GotoSection.srv"
  "srv/ListSections.srv"
  "srv/SetShelf.srv"
)

ament_export_dependencies(rosidl_default_runtime)
ament_package()
