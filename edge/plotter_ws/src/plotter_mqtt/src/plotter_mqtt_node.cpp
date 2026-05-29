#include <mosquitto.h>

#include <atomic>
#include <cstring>
#include <memory>
#include <string>

#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/string.hpp"

class PlotterMqttNode : public rclcpp::Node
{
public:
  PlotterMqttNode()
  : Node("plotter_mqtt_node")
  {
    this->declare_parameter<std::string>("broker_host", "your-domain.example.com");
    this->declare_parameter<int>("broker_port", 1883);
    this->declare_parameter<int>("keepalive", 60);
    this->declare_parameter<std::string>("client_id", "plotter_mqtt_node");
    this->declare_parameter<std::string>("sub_topic", "plotter/cmd");
    this->declare_parameter<std::string>("pub_topic", "plotter/status");
    // MQTT 인증 (docs/api/mqtt/protocol.md §1 — s302 / 1)
    // 빈 문자열이면 인증 없이 연결 (개발 단계 호환).
    this->declare_parameter<std::string>("username", "");
    this->declare_parameter<std::string>("password", "");

    broker_host_ = this->get_parameter("broker_host").as_string();
    broker_port_ = this->get_parameter("broker_port").as_int();
    keepalive_   = this->get_parameter("keepalive").as_int();
    client_id_   = this->get_parameter("client_id").as_string();
    sub_topic_   = this->get_parameter("sub_topic").as_string();
    pub_topic_   = this->get_parameter("pub_topic").as_string();
    username_    = this->get_parameter("username").as_string();
    password_    = this->get_parameter("password").as_string();

    mqtt_to_ros_pub_ = this->create_publisher<std_msgs::msg::String>("mqtt_in", 10);
    ros_to_mqtt_sub_ = this->create_subscription<std_msgs::msg::String>(
      "mqtt_out", 10,
      std::bind(&PlotterMqttNode::onRosMessage, this, std::placeholders::_1));

    mosquitto_lib_init();
    mosq_ = mosquitto_new(client_id_.c_str(), true, this);
    if (!mosq_) {
      RCLCPP_FATAL(this->get_logger(), "mosquitto_new failed");
      throw std::runtime_error("mosquitto_new failed");
    }

    mosquitto_connect_callback_set(mosq_, &PlotterMqttNode::onConnect);
    mosquitto_disconnect_callback_set(mosq_, &PlotterMqttNode::onDisconnect);
    mosquitto_message_callback_set(mosq_, &PlotterMqttNode::onMqttMessage);

    // 인증 정보 설정 (둘 다 비어 있으면 무인증)
    if (!username_.empty()) {
      int auth_rc = mosquitto_username_pw_set(
        mosq_, username_.c_str(),
        password_.empty() ? nullptr : password_.c_str());
      if (auth_rc != MOSQ_ERR_SUCCESS) {
        RCLCPP_ERROR(this->get_logger(),
          "mosquitto_username_pw_set failed: %s",
          mosquitto_strerror(auth_rc));
      } else {
        RCLCPP_INFO(this->get_logger(),
          "MQTT auth set (user=%s)", username_.c_str());
      }
    }

    int rc = mosquitto_connect(mosq_, broker_host_.c_str(), broker_port_, keepalive_);
    if (rc != MOSQ_ERR_SUCCESS) {
      RCLCPP_ERROR(this->get_logger(), "MQTT connect failed: %s", mosquitto_strerror(rc));
    } else {
      RCLCPP_INFO(this->get_logger(), "MQTT connecting to %s:%d", broker_host_.c_str(), broker_port_);
    }

    rc = mosquitto_loop_start(mosq_);
    if (rc != MOSQ_ERR_SUCCESS) {
      RCLCPP_ERROR(this->get_logger(), "mosquitto_loop_start failed: %s", mosquitto_strerror(rc));
    }
  }

  ~PlotterMqttNode() override
  {
    if (mosq_) {
      mosquitto_disconnect(mosq_);
      mosquitto_loop_stop(mosq_, true);
      mosquitto_destroy(mosq_);
    }
    mosquitto_lib_cleanup();
  }

private:
  void onRosMessage(const std_msgs::msg::String::SharedPtr msg)
  {
    if (!connected_.load()) {
      RCLCPP_WARN(this->get_logger(), "MQTT not connected, drop publish");
      return;
    }
    int rc = mosquitto_publish(
      mosq_, nullptr, pub_topic_.c_str(),
      static_cast<int>(msg->data.size()), msg->data.data(), 0, false);
    if (rc != MOSQ_ERR_SUCCESS) {
      RCLCPP_ERROR(this->get_logger(), "MQTT publish failed: %s", mosquitto_strerror(rc));
    }
  }

  static void onConnect(struct mosquitto * mosq, void * obj, int rc)
  {
    auto * self = static_cast<PlotterMqttNode *>(obj);
    if (rc == 0) {
      self->connected_.store(true);
      RCLCPP_INFO(self->get_logger(), "MQTT connected, subscribe: %s", self->sub_topic_.c_str());
      mosquitto_subscribe(mosq, nullptr, self->sub_topic_.c_str(), 0);
    } else {
      RCLCPP_ERROR(self->get_logger(), "MQTT connect rc=%d", rc);
    }
  }

  static void onDisconnect(struct mosquitto *, void * obj, int rc)
  {
    auto * self = static_cast<PlotterMqttNode *>(obj);
    self->connected_.store(false);
    RCLCPP_WARN(self->get_logger(), "MQTT disconnected rc=%d", rc);
  }

  static void onMqttMessage(struct mosquitto *, void * obj, const struct mosquitto_message * message)
  {
    auto * self = static_cast<PlotterMqttNode *>(obj);
    std_msgs::msg::String out;
    out.data.assign(static_cast<const char *>(message->payload), message->payloadlen);
    RCLCPP_INFO(self->get_logger(), "MQTT recv [%s] %s", message->topic, out.data.c_str());
    self->mqtt_to_ros_pub_->publish(out);
  }

  std::string broker_host_;
  int broker_port_;
  int keepalive_;
  std::string client_id_;
  std::string sub_topic_;
  std::string pub_topic_;
  std::string username_;
  std::string password_;

  struct mosquitto * mosq_{nullptr};
  std::atomic<bool> connected_{false};

  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr mqtt_to_ros_pub_;
  rclcpp::Subscription<std_msgs::msg::String>::SharedPtr ros_to_mqtt_sub_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<PlotterMqttNode>());
  rclcpp::shutdown();
  return 0;
}
