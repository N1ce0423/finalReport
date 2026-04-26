#ifndef ZIGBEE_MODE_ED
#error "请在 Tools -> Zigbee Mode 中选择 Zigbee End Device (ZED)!"
#endif

#include "Zigbee.h"
#include "DHT.h"

#define DHTPIN 4       
#define DHTTYPE DHT11  
DHT dht(DHTPIN, DHTTYPE);

ZigbeeTempSensor zbTempSensor(10);

void setup() {
  Serial.begin(115200);
  delay(5000); 
  Serial.println("\n--- ESP32-C6 启动，准备初始化 ---");

  dht.begin();

  zbTempSensor.setManufacturerAndModel("DIY_Sensor", "DHT11_Temp_Hum");

  zbTempSensor.setMinMaxValue(0, 50); 
  zbTempSensor.setTolerance(1); 
  
 
  zbTempSensor.addHumiditySensor(0, 100, 1); 
  
  Zigbee.addEndpoint(&zbTempSensor);

  Serial.println("正在启动 Zigbee 协议栈...");
  if (!Zigbee.begin()) {
    Serial.println("Zigbee 启动失败!");
    while (1); 
  }
  Serial.println("Zigbee 启动成功，进入配对模式！");
}

void loop() {
  delay(10000);

  float humidity = dht.readHumidity();
  float temperature = dht.readTemperature();

  if (isnan(humidity) || isnan(temperature)) {
    Serial.println("读取失败，请检查接线！");
    return;
  }

  Serial.printf("读取成功！温度: %.2f °C, 湿度: %.2f %%\n", temperature, humidity);

  zbTempSensor.setTemperature(temperature); 
  zbTempSensor.setHumidity(humidity); 
}