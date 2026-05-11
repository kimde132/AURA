#include "plotter_section/section_store.hpp"

#include <yaml-cpp/yaml.h>

#include <algorithm>
#include <fstream>

namespace plotter_section
{

bool SectionStore::load(const std::string & path)
{
  YAML::Node root;
  try {
    root = YAML::LoadFile(path);
  } catch (const YAML::Exception &) {
    return false;
  }

  if (root["shelf"]) {
    shelf_.width = root["shelf"]["width"].as<double>(800.0);
    shelf_.height = root["shelf"]["height"].as<double>(600.0);
  }

  sections_.clear();
  if (root["sections"] && root["sections"].IsSequence()) {
    for (const auto & node : root["sections"]) {
      Section s;
      s.name = node["name"].as<std::string>();
      s.x = node["x"].as<double>();
      s.y = node["y"].as<double>();
      s.width = node["width"].as<double>();
      s.height = node["height"].as<double>();
      sections_.push_back(s);
    }
  }
  return true;
}

bool SectionStore::save(const std::string & path) const
{
  YAML::Emitter out;
  out << YAML::BeginMap;

  out << YAML::Key << "shelf";
  out << YAML::Value << YAML::BeginMap
      << YAML::Key << "width" << YAML::Value << shelf_.width
      << YAML::Key << "height" << YAML::Value << shelf_.height
      << YAML::EndMap;

  out << YAML::Key << "sections";
  out << YAML::Value << YAML::BeginSeq;
  for (const auto & s : sections_) {
    out << YAML::BeginMap
        << YAML::Key << "name"   << YAML::Value << s.name
        << YAML::Key << "x"      << YAML::Value << s.x
        << YAML::Key << "y"      << YAML::Value << s.y
        << YAML::Key << "width"  << YAML::Value << s.width
        << YAML::Key << "height" << YAML::Value << s.height
        << YAML::EndMap;
  }
  out << YAML::EndSeq;
  out << YAML::EndMap;

  std::ofstream f(path);
  if (!f) {
    return false;
  }
  f << out.c_str() << "\n";
  return static_cast<bool>(f);
}

void SectionStore::set_shelf(double width, double height)
{
  shelf_.width = width;
  shelf_.height = height;
}

std::optional<std::string> SectionStore::add(const Section & s)
{
  if (s.name.empty()) {
    return "name must not be empty";
  }
  if (s.width <= 0 || s.height <= 0) {
    return "width/height must be positive";
  }
  if (s.x < 0 || s.y < 0
    || s.x + s.width > shelf_.width
    || s.y + s.height > shelf_.height)
  {
    return "section out of shelf bounds";
  }
  for (auto & existing : sections_) {
    if (existing.name == s.name) {
      existing = s;  // overwrite by name
      return std::nullopt;
    }
  }
  sections_.push_back(s);
  return std::nullopt;
}

std::optional<std::string> SectionStore::remove(const std::string & name)
{
  auto it = std::find_if(
    sections_.begin(), sections_.end(),
    [&](const Section & s) { return s.name == name; });
  if (it == sections_.end()) {
    return "section not found: " + name;
  }
  sections_.erase(it);
  return std::nullopt;
}

std::optional<Section> SectionStore::find(const std::string & name) const
{
  auto it = std::find_if(
    sections_.begin(), sections_.end(),
    [&](const Section & s) { return s.name == name; });
  if (it == sections_.end()) {
    return std::nullopt;
  }
  return *it;
}

}  // namespace plotter_section
