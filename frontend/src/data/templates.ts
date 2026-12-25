export interface ProjectTemplate {
  id: string;
  name: string;
  category: "IoT" | "Robotics" | "Home Automation" | "Sensor Systems" | "Industrial Automation";
  difficulty: "Beginner" | "Intermediate";
  board: string;
  boardLabel: string;
  components: string[];
  description: string;
  prompt: string;
  featured?: boolean;
}

export const PROJECT_TEMPLATES: ProjectTemplate[] = [
  {
    id: "smart-irrigation",
    name: "Smart Irrigation System",
    category: "IoT",
    difficulty: "Intermediate",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["Soil Moisture Sensor", "5V Relay Module", "DC Water Pump", "I2C LCD 16x2", "Push Button"],
    description: "Monitors soil moisture continuously, triggers a relay-isolated pump when dry, shows status on LCD, and supports manual override.",
    prompt:
      "Create an automatic irrigation system using Arduino Uno. Monitor soil moisture and automatically turn on a water pump when the soil becomes dry. Show the moisture level on an LCD and provide manual control.",
    featured: true,
  },
  {
    id: "smart-streetlight",
    name: "Smart Streetlight",
    category: "Home Automation",
    difficulty: "Beginner",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["LDR Photoresistor", "10kΩ Resistor", "5mm LED", "220Ω Resistor"],
    description: "Automatic dusk-to-dawn streetlight using an LDR voltage divider with hysteresis to prevent LED flicker.",
    prompt:
      "Create an automatic streetlight system using Arduino Uno and an LDR. Turn on an LED when the surrounding environment becomes dark.",
  },
  {
    id: "climate-monitor",
    name: "Climate Monitor",
    category: "Sensor Systems",
    difficulty: "Beginner",
    board: "arduino_nano_classic",
    boardLabel: "Arduino Nano Classic",
    components: ["DHT22 Sensor", "OLED SSD1306", "Active Buzzer"],
    description: "Compact ambient temperature and humidity monitor with live I2C OLED display and audible alert buzzer.",
    prompt:
      "Build a temperature and humidity monitor using Arduino Nano, DHT22 sensor, and an OLED SSD1306 display with a buzzer alert.",
  },
  {
    id: "parking-sensor",
    name: "Parking Sensor",
    category: "Sensor Systems",
    difficulty: "Beginner",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["HC-SR04 Ultrasonic", "OLED SSD1306", "Active Buzzer"],
    description: "Ultrasonic distance monitor displaying live range on an OLED screen with proximity buzzer alert.",
    prompt:
      "Build an ultrasonic distance monitor using Arduino Uno and HC-SR04 with an OLED display and active buzzer warning when an object is close.",
  },
  {
    id: "ir-obstacle-gate",
    name: "IR Obstacle Gate",
    category: "Robotics",
    difficulty: "Beginner",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["IR Obstacle Sensor", "SG90 Micro Servo", "5mm LED", "220Ω Resistor"],
    description: "Automated barrier gate using an IR obstacle sensor to actuate an SG90 servo with indicator LED.",
    prompt:
      "Create an automatic barrier gate using Arduino Uno, an IR obstacle sensor, and an SG90 servo motor with a status LED indicator.",
  },
  {
    id: "bluetooth-relay",
    name: "Bluetooth Relay Controller",
    category: "Home Automation",
    difficulty: "Intermediate",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["HC-05 Bluetooth", "5V Relay Module", "Push Button"],
    description: "Wireless relay switch over Bluetooth SPP serial with a hardware manual override push button.",
    prompt:
      "Design a wireless appliance controller using Arduino Uno, HC-05 Bluetooth module, a 5V relay module, and a manual override push button.",
  },
  {
    id: "dual-motor-driver",
    name: "Dual-Motor Robot Driver",
    category: "Robotics",
    difficulty: "Intermediate",
    board: "arduino_mega_2560",
    boardLabel: "Arduino Mega 2560",
    components: ["L298N Motor Driver", "DC Motor", "HC-SR04 Ultrasonic", "5mm LED"],
    description: "H-bridge motor controller paired with ultrasonic obstacle detection on Arduino Mega 2560.",
    prompt:
      "Build a DC motor controller using Arduino Mega 2560, L298N motor driver module, DC motor, ultrasonic distance sensor, and status LED.",
  },
  {
    id: "wifi-greenhouse",
    name: "Wi-Fi Greenhouse Sensor Node",
    category: "Industrial Automation",
    difficulty: "Intermediate",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["DHT11 Sensor", "Soil Moisture Sensor", "ESP8266 ESP-01", "I2C LCD 16x2"],
    description: "Multi-sensor greenhouse telemetry node with local LCD readout and Wi-Fi UART transceiver.",
    prompt:
      "Create a greenhouse monitor using Arduino Uno, DHT11 temperature sensor, soil moisture sensor, ESP8266 Wi-Fi module, and an I2C 16x2 LCD.",
  },
];
