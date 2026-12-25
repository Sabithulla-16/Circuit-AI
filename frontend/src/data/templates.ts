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
    name: "Climate Monitor (DHT22 + OLED)",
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
  {
    id: "smart-room-fan",
    name: "Temperature-Controlled Fan Relay",
    category: "Home Automation",
    difficulty: "Beginner",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["DHT22 Sensor", "5V Relay Module", "I2C LCD 16x2", "5mm LED"],
    description: "Reads room temperature with DHT22, switches a fan via relay above threshold, and shows live stats on LCD.",
    prompt:
      "Build a temperature-controlled fan switch using Arduino Uno, DHT22 sensor, 5V relay module, I2C 16x2 LCD, and status LED.",
  },
  {
    id: "water-level-alarm",
    name: "Soil Dryness Alarm (Buzzer + LED)",
    category: "Sensor Systems",
    difficulty: "Beginner",
    board: "arduino_nano_classic",
    boardLabel: "Arduino Nano Classic",
    components: ["Soil Moisture Sensor", "Active Buzzer", "5mm LED", "220Ω Resistor"],
    description: "Low-cost plant alert system using a piezo buzzer and indicator LED without a pump or display.",
    prompt:
      "Create a simple plant dryness alarm using Arduino Nano, soil moisture sensor, active buzzer, and an indicator LED.",
  },
  {
    id: "motion-alarm",
    name: "IR Doorway Entry Alarm",
    category: "Home Automation",
    difficulty: "Beginner",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["IR Obstacle Sensor", "Active Buzzer", "5mm LED", "Push Button"],
    description: "Detects doorway passage with an IR sensor, triggers buzzer and LED, and includes a disarm push button.",
    prompt:
      "Build an IR doorway entry alarm using Arduino Uno, IR obstacle sensor, active buzzer, LED indicator, and a manual override push button.",
  },
  {
    id: "smart-bin",
    name: "Touchless Smart Dustbin",
    category: "Robotics",
    difficulty: "Beginner",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["HC-SR04 Ultrasonic", "SG90 Micro Servo", "5mm LED"],
    description: "Opens the lid automatically using a servo motor when the ultrasonic sensor detects a hand nearby.",
    prompt:
      "Create a touchless smart dustbin using Arduino Uno, HC-SR04 ultrasonic sensor, SG90 servo motor, and a status LED.",
  },
  {
    id: "night-garden-light",
    name: "Auto Night Garden Lamp + Soil Check",
    category: "IoT",
    difficulty: "Intermediate",
    board: "arduino_uno_r3",
    boardLabel: "Arduino Uno R3",
    components: ["LDR Photoresistor", "Soil Moisture Sensor", "5V Relay Module", "5mm LED"],
    description: "Dual-sensor outdoor controller that turns on a garden lamp in the dark and reports soil moisture state.",
    prompt:
      "Create a garden automation controller using Arduino Uno, LDR light sensor, soil moisture sensor, 5V relay module, and an indicator LED.",
  },
  {
    id: "bt-robot-car",
    name: "Bluetooth Obstacle-Aware Rover",
    category: "Robotics",
    difficulty: "Intermediate",
    board: "arduino_mega_2560",
    boardLabel: "Arduino Mega 2560",
    components: ["HC-05 Bluetooth", "L298N Motor Driver", "DC Motor", "HC-SR04 Ultrasonic"],
    description: "Wireless Bluetooth rover with L298N drive stage and automatic ultrasonic collision stop.",
    prompt:
      "Build a Bluetooth rover using Arduino Mega 2560, HC-05 Bluetooth module, L298N motor driver, DC motor, and HC-SR04 ultrasonic sensor.",
  },
  {
    id: "lab-env-logger",
    name: "Bench Environment Monitor (DHT22 + LDR)",
    category: "Industrial Automation",
    difficulty: "Intermediate",
    board: "arduino_leonardo",
    boardLabel: "Arduino Leonardo",
    components: ["DHT22 Sensor", "LDR Photoresistor", "OLED SSD1306", "Active Buzzer"],
    description: "Monitors ambient light, temperature, and humidity on Arduino Leonardo with live OLED telemetry.",
    prompt:
      "Build a lab environment monitor using Arduino Leonardo, DHT22 sensor, LDR light sensor, OLED SSD1306 display, and buzzer alert.",
  },
  {
    id: "servo-sun-indicator",
    name: "Light-Tracking Servo Indicator",
    category: "Sensor Systems",
    difficulty: "Beginner",
    board: "arduino_nano_classic",
    boardLabel: "Arduino Nano Classic",
    components: ["LDR Photoresistor", "10kΩ Resistor", "SG90 Micro Servo", "5mm LED"],
    description: "Sweeps an SG90 servo indicator based on ambient LDR brightness with a dusk status LED.",
    prompt:
      "Create a light-reactive servo indicator using Arduino Nano, LDR photoresistor, SG90 servo motor, and an indicator LED.",
  },
];
