# Supported Hardware & Simulation Limits

## Initial Verified Boards
- Arduino Uno R3 (`arduino:avr:uno`) — 5V logic, 14 digital (6 PWM), 6 analog, 40mA absolute max per pin (20mA recommended).
- Arduino Nano Classic (`arduino:avr:nano`) — 5V logic, 14 digital, 8 analog.
- Arduino Mega 2560 (`arduino:avr:mega`) — 5V logic, 54 digital, 16 analog.
- Arduino Leonardo (`arduino:avr:leonardo`) — 5V logic, 20 digital, 12 analog.

## Initial Verified Component Catalogue
- **Sensors**: LDR (GL5528 photoresistor), HC-SR04 ultrasonic sensor, IR obstacle sensor module, DHT11, DHT22, Capacitive/resistive soil moisture sensor module.
- **Actuators**: 5V relay module (single channel), SG90 micro servo, DC motor (5V/12V small), Piezo active buzzer.
- **Displays**: LCD 16x2 (HD44780), I2C LCD 16x2 (PCF8574), OLED 0.96" SSD1306 (I2C).
- **Communication**: HC-05 Bluetooth module, ESP8266 ESP-01 module.
- **Passives & Discrete**: LED (5mm standard), Resistor (220Ω, 330Ω, 10kΩ), Capacitor (100µF, 0.1µF), Diode (1N4007), NPN Transistor (2N2222), N-channel MOSFET (IRLZ44N), L298N Motor Driver Module.
- **Controls**: Tactile Push Button.

## Simulation Honesty Policy
`ngspice` performs analog/circuit-level simulation. It does **not** emulate ATmega328P firmware execution or proprietary sensor ICs.
- Supported subcircuits (e.g., LDR voltage divider, LED + series resistor driver, RC filter, NPN/MOSFET load switching) generate real `.cir` netlists and run on `ngspice` when the binary is installed.
- Unsupported modules (e.g., DHT11/22 digital protocol, HC-SR04 acoustic echo, OLED I2C framebuffer, Arduino MCU execution) are explicitly marked `unsupported` or `partial` in the simulation report.
