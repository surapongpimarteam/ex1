#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

// 1. แก้ไขข้อมูล Wi-Fi (ต้องเป็น 2.4GHz เท่านั้น)
const char* WIFI_SSID     = "Surapong 2.4G";
const char* WIFI_PASSWORD = "Pima1882";

// 2. แก้ไขข้อมูล MQTT Broker ให้ตรงกับหน้าเว็บ GitHub Pages
const char* MQTT_HOST     = "gnu.lmq.cloudamqp.com";
const int   MQTT_PORT     = 8883;
const char* MQTT_USER     = "fzbkmeep:fzbkmeep";
//const char* MQTT_USER     = "fzbkmeep";
const char* MQTT_PASS     = "IZ2--DPUl28EdMqkXZS3SG_DD5swRtlG";
const char* MQTT_TOPIC    = "lab/esp32c3/demo01/count";

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// ใช้ขาเดิมที่จอติดแล้ว (หากจอไม่ติดให้สลับเป็น SDA=21, SCL=22 หรือ SDA=5, SCL=4)
#define I2C_SDA 5
#define I2C_SCL 4

WiFiClientSecure espClient;
PubSubClient mqttClient(espClient);

String wifiState = "WIFI: WAIT";
String mqttState = "MQTT: WAIT";
String countText = "--";
unsigned long rxTotal = 0;

void updateScreen() {
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  // บรรทัดที่ 1: สถานะ Wi-Fi (ตัวเล็ก)
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println(wifiState);

  // บรรทัดที่ 2: สถานะ MQTT (ตัวเล็ก)
  display.setCursor(0, 10);
  display.println(mqttState);

  display.drawFastHLine(0, 20, SCREEN_WIDTH, SSD1306_WHITE);

  // บรรทัดที่ 3: ค่าตัวเลขที่ส่งมาจาก GitHub (ขนาดกลาง อ่านง่ายไม่ล้นจอ)
  display.setTextSize(1);
  display.setCursor(0, 26);
  display.print("CNT: ");
  display.println(countText);

  // บรรทัดที่ 4: จำนวนครั้งที่รับข้อมูลสำเร็จ (ยืนยันว่าข้อมูลวิ่งจริง)
  display.setTextSize(1);
  display.setCursor(0, 52);
  display.printf("Received: %lu msg", rxTotal);

  display.display();
}

void onMqttMessage(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) {
    msg += static_cast<char>(payload[i]);
  }
  msg.trim();
  rxTotal++;

  JsonDocument doc;
  if (deserializeJson(doc, msg) == DeserializationError::Ok && !doc["count"].isNull()) {
    countText = String(doc["count"].as<long>());
  } else {
    countText = msg.substring(0, 8);
  }

  mqttState = "MQTT: LINKED (OK)";
  Serial.printf("RX #%lu -> %s\n", rxTotal, countText.c_str());
  updateScreen();
}

void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int dots = 0;
  while (WiFi.status() != WL_CONNECTED) {
    dots = (dots + 1) % 4;
    wifiState = "WIFI: CONNECTING";
    for (int i = 0; i < dots; i++) wifiState += ".";
    updateScreen();
    delay(500);
  }

  wifiState = "IP: " + WiFi.localIP().toString();
  updateScreen();
}

void connectMQTT() {
  espClient.setInsecure();
  mqttClient.setServer(MQTT_HOST, MQTT_PORT);
  mqttClient.setCallback(onMqttMessage);

  while (!mqttClient.connected()) {
    mqttState = "MQTT: CONNECTING...";
    updateScreen();

    String clientId = "esp32-" + String((uint32_t)ESP.getEfuseMac(), HEX);
    if (mqttClient.connect(clientId.c_str(), MQTT_USER, MQTT_PASS)) {
      mqttClient.subscribe(MQTT_TOPIC);
      mqttState = "MQTT: READY (WAIT DATA)";
      updateScreen();
    } else {
      // แสดงรหัส Error บนจอถ้าต่อ Broker ไม่ติด
      mqttState = "MQTT ERR rc=" + String(mqttClient.state());
      updateScreen();
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin(I2C_SDA, I2C_SCL);

  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    while (true) { delay(1000); }
  }

  updateScreen();
  connectWiFi();
  connectMQTT();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    connectWiFi();
  }
  if (!mqttClient.connected()) {
    connectMQTT();
  }
  mqttClient.loop();
}
