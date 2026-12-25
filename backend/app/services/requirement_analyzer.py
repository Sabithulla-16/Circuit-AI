from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.hardware.catalogue import COMPONENTS_DATA
from app.schemas.hps import HPSFunctionalRule, HPSRequirement
from app.services.llm.router import ModelRouter

ALLOWED_COMPONENT_IDS = [c["id"] for c in COMPONENTS_DATA]

# Patterns for hardware/platforms outside the verified low-voltage Arduino catalogue.
_UNSUPPORTED_PATTERNS: List[Tuple[str, str]] = [
    (r"\besp32(?:-cam|-s2|-s3|-c3)?\b", "ESP32 board"),
    (r"\braspberry\s*pi\b|\brpi\b", "Raspberry Pi"),
    (r"\bstm32\b|\bteensy\b|\brp2040\b|\bpico\b|\bnrf52\b|\bjetson\b|\bfpga\b|\bbeaglebone\b", "Unsupported microcontroller/SBC"),
    (r"\barduino\s+(?:due|giga|portenta|mkr)\b", "Unsupported Arduino board family"),
    (r"\b(?:camera|ov7670|webcam|image\s+recognition|face\s+detection|computer\s+vision|yolo|opencv)\b", "Camera / Computer Vision"),
    (r"\b(?:gps|neo-6m|neo-7m|neo-8m|gnss)\b", "GPS module"),
    (r"\b(?:lora|sx1278|sx1276|rfm95)\b", "LoRa radio module"),
    (r"\b(?:rfid|rc522|mfrc522|nfc|pn532)\b", "RFID / NFC reader"),
    (r"\bfingerprint\b|\bbarcode\s+scanner\b", "Biometric / Barcode module"),
    (r"\b(?:stepper|nema\s*17|a4988|drv8825|uln2003|28byj)\b", "Stepper motor / driver"),
    (r"\b(?:brushless|bldc|\besc\b|drone|quadcopter|flight\s+controller)\b", "Brushless motor / Drone"),
    (r"\b(?:tft|hdmi|vga|e-?ink|epaper|nextion|touch\s*screen|led\s+matrix|max7219|ws2812|neopixel)\b", "Unsupported display / addressable LED strip"),
    (r"\b(?:sd\s*card|micro\s*sd|sd\s+module)\b", "SD Card module"),
    (r"\b(?:gsm|sim800|sim900|gprs|4g\b|lte\b|5g\b|cellular)\b", "Cellular / GSM module"),
    (r"\b(?:zigbee|xbee|can\s*bus|mcp2515|ethernet|w5500|enc28j60)\b", "Industrial / Ethernet / Zigbee module"),
    (r"\b(?:rtc\b|ds3231|ds1307)\b", "Real-Time Clock (RTC) module"),
    (r"\b(?:load\s*cell|hx711|weight\s+sensor|strain\s+gauge)\b", "Load cell / HX711 scale"),
    (r"\b(?:ph\s+sensor|ecg\b|emg\b|pulse\s+oximeter|max30102|heart\s*rate\s+sensor)\b", "Specialized medical / chemical sensor"),
    (r"\b(?:lidar|vl53l0x|tof\s+sensor)\b", "LiDAR / Time-of-Flight sensor"),
    (r"\b(?:mp3|dfplayer|i2s\s+audio|audio\s+amplifier|microphone\s+array|speech\s+recognition|voice\s+recognition)\b", "Audio / MP3 / Voice module"),
    (r"\b(?:keypad|4x4\s+keypad|rotary\s+encoder|joystick|ir\s+remote)\b", "Keypad / Encoder / Joystick"),
    (r"\b(?:solenoid|peltier|stepper)\b", "Solenoid / Peltier actuator"),
    (r"\b(?:220\s*v|230\s*v|240\s*v|110\s*v|120\s*v|ac\s+mains|mains\s+voltage|high\s+voltage|inverter)\b", "Mains / High-voltage AC hardware"),
    (r"\b(?:thermocouple|max6675|color\s+sensor|tcs3200|gesture\s+sensor|apds9960)\b", "Specialized sensor not in catalogue"),
]

_SUPPORTED_BOARDS = {"arduino_uno_r3", "arduino_nano_classic", "arduino_mega_2560", "arduino_leonardo"}


def check_prompt_scope(prompt: str, board_id: str = "arduino_uno_r3") -> Dict[str, Any]:
    """
    Deterministically verify whether a user's prompt stays within the verified Arduino component catalogue
    and low-voltage DC engineering scope. Returns clear details when beyond supported components.
    """
    p = (prompt or "").lower()
    unsupported: List[str] = []

    if board_id and board_id not in _SUPPORTED_BOARDS:
        unsupported.append(f"Board '{board_id}' (only Arduino Uno R3, Nano Classic, Mega 2560, and Leonardo are supported)")

    for pattern, label in _UNSUPPORTED_PATTERNS:
        if re.search(pattern, p):
            if label not in unsupported:
                unsupported.append(label)

    if unsupported:
        items_str = ", ".join(unsupported)
        return {
            "supported": False,
            "unsupported_items": unsupported,
            "message": (
                f"This idea goes beyond the currently supported components: {items_str}. "
                "Please revise your prompt to use supported low-voltage Arduino parts "
                "(Uno/Nano/Mega/Leonardo with sensors like LDR, Soil Moisture, HC-SR04, IR, DHT11/22, "
                "DS18B20, PIR, MQ-2, BMP280, MPU6050, Rain, Sound, Flame, Potentiometer; displays like "
                "OLED SSD1306 or LCD 16x2; actuators like LED, RGB LED, Servo, Relay, DC Motor/L298N, Buzzer; "
                "and HC-05 Bluetooth or ESP8266 ESP-01 Wi-Fi)."
            ),
        }
    return {"supported": True, "unsupported_items": [], "message": "Prompt is within supported component scope."}


def _deterministic_analyze(prompt: str, answers: Dict[str, Any]) -> Dict[str, Any]:
    """Reliable keyword-based requirement extraction when LLM keys are absent or as validation baseline."""
    p = prompt.lower()
    selected_ids: List[str] = []
    requirements: List[Dict[str, Any]] = []
    rules: List[Dict[str, Any]] = []
    clarifications: List[Dict[str, Any]] = []
    assumptions: List[str] = []

    req_idx = 1

    def add_req(cat: str, desc: str, src: str = "prompt") -> None:
        nonlocal req_idx
        requirements.append({"id": f"REQ-{req_idx:02d}", "category": cat, "description": desc, "priority": "required", "source": src})
        req_idx += 1

    def add_comp(cid: str) -> None:
        if cid not in selected_ids:
            selected_ids.append(cid)

    # Detect sensors
    if any(k in p for k in ["ldr", "photoresistor", "light sensor", "streetlight", "street light", "dark"]):
        add_comp("ldr_gl5528")
        add_comp("resistor_10k")
        add_req("sensing", "Measure ambient light level continuously using an LDR voltage divider (10kΩ pull-down).")
        assumptions.append("Assumed GL5528 LDR in a 5V/10kΩ voltage divider (higher dark resistance lowers A0 reading).")

    if any(k in p for k in ["soil", "moisture", "irrigation", "plant", "watering"]):
        add_comp("soil_moisture_module")
        add_req("sensing", "Monitor soil moisture level via analog sensor input.")

    if any(k in p for k in ["ultrasonic", "hc-sr04", "distance", "obstacle", "range"]):
        if "ir" in p and "ultrasonic" not in p and "hc-sr04" not in p:
            add_comp("ir_obstacle_sensor")
            add_req("sensing", "Detect nearby obstacles using an IR proximity sensor module.")
        else:
            add_comp("hc_sr04")
            add_req("sensing", "Measure distance using the HC-SR04 ultrasonic sensor.")

    if "dht22" in p or "am2302" in p:
        add_comp("dht22")
        add_req("sensing", "Read ambient temperature and humidity with DHT22 sensor.")
    elif "dht11" in p or ("temp" in p and "humid" in p):
        add_comp("dht11")
        add_req("sensing", "Read ambient temperature and humidity with DHT11 sensor.")

    if "ir sensor" in p or "infrared" in p:
        add_comp("ir_obstacle_sensor")
        add_req("sensing", "Detect object presence with IR obstacle sensor.")

    # Detect actuators
    if any(k in p for k in ["led", "streetlight", "street light", "lamp", "light on", "indicator"]):
        add_comp("led_5mm_yellow")
        add_comp("resistor_220")
        add_req("actuation", "Drive a 5mm indicator LED through a 220Ω current-limiting resistor.")

    if any(k in p for k in ["pump", "relay", "water pump", "valve", "irrigation"]):
        add_comp("relay_module_5v")
        add_comp("dc_motor_5v")
        add_req("actuation", "Switch the water pump via a 5V single-channel relay module (never directly from an MCU pin).")
        if "pump_voltage" not in answers and "5v" not in p and "12v" not in p:
            clarifications.append({
                "id": "pump_voltage",
                "question": "What is the operating voltage of your water pump?",
                "options": ["5V DC (USB / regulated 5V)", "12V DC (external supply via relay)"],
            })
            assumptions.append("Awaiting confirmation of pump operating voltage (never assume high-current ratings).")

    if "servo" in p or "sg90" in p:
        add_comp("servo_sg90")
        add_comp("capacitor_100uf")
        add_req("actuation", "Control an SG90 micro servo via a PWM pin with a 100µF decoupling capacitor on the 5V rail.")

    if "buzzer" in p or "alarm" in p or "beep" in p:
        add_comp("buzzer_active_5v")
        add_req("actuation", "Sound an audible alert using a 5V active piezo buzzer.")

    if "dc motor" in p and "pump" not in p:
        add_comp("l298n_driver")
        add_comp("dc_motor_5v")
        add_req("actuation", "Drive a DC motor safely through an L298N dual H-bridge driver module.")

    # Detect displays
    if "oled" in p or "ssd1306" in p:
        add_comp("oled_ssd1306_i2c")
        add_req("display", "Display real-time status and readings on a 0.96\" SSD1306 I2C OLED display.")
    elif "lcd" in p:
        add_comp("lcd_16x2_i2c")
        add_req("display", "Display real-time sensor readings on a 16x2 I2C LCD display.")
    elif any(k in p for k in ["show the moisture", "show moisture", "display level"]):
        add_comp("lcd_16x2_i2c")
        add_req("display", "Display moisture percentage and pump status on a 16x2 I2C LCD display.")

    # Detect communication
    if "bluetooth" in p or "hc-05" in p:
        add_comp("hc_05")
        add_req("functional", "Enable serial wireless communication via HC-05 Bluetooth module.")
    if "wifi" in p or "wi-fi" in p or "esp8266" in p:
        add_comp("esp8266_esp01")
        add_req("functional", "Add Wi-Fi connectivity via ESP8266 ESP-01 (3.3V logic/power caution).")

    # Detect manual control
    if any(k in p for k in ["manual", "button", "override", "switch", "toggle"]):
        add_comp("push_button")
        add_req("control", "Provide a tactile push button (INPUT_PULLUP) for manual override control.")

    # Fallback if prompt was very generic
    if not selected_ids:
        add_comp("led_5mm_yellow")
        add_comp("resistor_220")
        add_req("functional", "Provide a baseline status LED indicator with 220Ω series resistor.")
        assumptions.append("No specific sensors/actuators matched the catalogue; defaulted to an indicator LED circuit.")

    # Derive title
    if "streetlight" in p or "street light" in p:
        name = "Automatic Streetlight System"
    elif "irrigation" in p or ("soil" in p and "pump" in p):
        name = "Automatic Irrigation System"
    elif "dht" in p or ("temp" in p and "humid" in p):
        name = "Environment Monitor"
    elif "ultrasonic" in p or "hc-sr04" in p or "distance" in p:
        name = "Ultrasonic Distance Monitor"
    else:
        words = re.sub(r"[^a-zA-Z0-9\s]", "", prompt).split()
        name = " ".join(words[:5]).title() or "Arduino Hardware Project"

    # Functional rules
    if "ldr_gl5528" in selected_ids and "led_5mm_yellow" in selected_ids:
        rules.append({
            "id": "RULE-01",
            "trigger": "Ambient light drops below threshold",
            "condition": "analogRead(LDR_PIN) < 400",
            "action": "Turn ON streetlamp LED (digitalWrite(LED_PIN, HIGH))",
            "parameters": {"dark_threshold_adc": 400, "hysteresis": 40},
        })
        rules.append({
            "id": "RULE-02",
            "trigger": "Ambient light rises above threshold + hysteresis",
            "condition": "analogRead(LDR_PIN) > 440",
            "action": "Turn OFF streetlamp LED (digitalWrite(LED_PIN, LOW))",
            "parameters": {"bright_threshold_adc": 440},
        })

    if "soil_moisture_module" in selected_ids and "relay_module_5v" in selected_ids:
        rules.append({
            "id": "RULE-01",
            "trigger": "Soil becomes dry",
            "condition": "moisture_percent < 35",
            "action": "Energize relay to start water pump",
            "parameters": {"dry_threshold_pct": 35, "wet_threshold_pct": 55},
        })
        if "push_button" in selected_ids:
            rules.append({
                "id": "RULE-02",
                "trigger": "Manual override button pressed",
                "condition": "digitalRead(MANUAL_BTN_PIN) == LOW",
                "action": "Toggle manual pump override mode",
                "parameters": {"debounce_ms": 50},
            })

    if not rules:
        rules.append({
            "id": "RULE-01",
            "trigger": "Main loop execution",
            "condition": "Every 500 ms",
            "action": "Read connected inputs, update outputs, and log status over Serial (9600 baud).",
            "parameters": {"poll_interval_ms": 500},
        })

    add_req("power", "Supply regulated 5V DC power from Arduino 5V rail or dedicated external supply if peak load exceeds 400mA.")

    return {
        "name": name,
        "description": prompt.strip()[:280],
        "selected_component_ids": selected_ids,
        "requirements": requirements,
        "functional_rules": rules,
        "clarification_questions": clarifications,
        "assumptions": assumptions,
    }


async def analyze_requirements(
    prompt: str,
    board_id: str,
    answers: Optional[Dict[str, Any]] = None,
    db: Optional[Session] = None,
    project_id: Optional[str] = None,
    user_keys: Optional[Dict[str, str]] = None,
) -> Tuple[Dict[str, Any], Optional[str], Optional[str]]:
    """
    Analyze natural-language prompt using configured LLM (Groq -> NVIDIA fallback),
    and strictly filter component choices against the verified hardware catalogue.
    Falls back cleanly to deterministic analysis if no LLM key is configured.
    """
    answers = answers or {}
    baseline = _deterministic_analyze(prompt, answers)
    router = ModelRouter(user_keys=user_keys)

    if not router.any_configured():
        return baseline, "deterministic", "rule-engine"

    system_msg = (
        "You are a hardware requirements extraction engine. Extract structured JSON from the user's Arduino project description.\n"
        f"ONLY choose component IDs from this verified catalogue list: {json.dumps(ALLOWED_COMPONENT_IDS)}.\n"
        "IMPORTANT: Include EVERY component, sensor, actuator, display, communication module, and manual control explicitly requested by the user. "
        "Do NOT omit or silently swap parts the user asked for.\n"
        "NEVER invent component specs, pin numbers, or electrical limits.\n"
        "Return JSON with keys: name (string), description (string), selected_component_ids (array of strings), "
        "requirements (array of {category, description}), functional_rules (array of {trigger, condition, action}), "
        "assumptions (array of strings)."
    )
    user_msg = f"Target board: {board_id}\nUser prompt: {prompt}\nClarification answers: {json.dumps(answers)}"

    try:
        resp = await router.generate(
            task="requirement_analysis",
            messages=[{"role": "system", "content": system_msg}, {"role": "user", "content": user_msg}],
            db=db,
            project_id=project_id,
            temperature=0.1,
            max_tokens=1200,
            json_mode=True,
        )
        if not resp:
            return baseline, "deterministic", "rule-engine"

        raw_text = resp.text.strip()
        # Strip accidental markdown code fences if a model ignores instruction
        if raw_text.startswith("```"):
            raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.DOTALL).strip()
        parsed = json.loads(raw_text)

        valid_ids = [cid for cid in parsed.get("selected_component_ids", []) if cid in ALLOWED_COMPONENT_IDS]
        # Preserve explicitly requested parts from prompt (never silently drop user-specified components)
        pl = prompt.lower()
        explicit_map = [
            (("water pump", "pump"), "dc_motor_5v"),
            (("relay",), "relay_module_5v"),
            (("dht22", "am2302"), "dht22"),
            (("dht11",), "dht11"),
            (("hc-sr04", "ultrasonic"), "hc_sr04"),
            (("oled", "ssd1306"), "oled_ssd1306_i2c"),
            (("lcd",), "lcd_16x2_i2c"),
            (("servo", "sg90"), "servo_sg90"),
            (("buzzer",), "buzzer_active_5v"),
            (("bluetooth", "hc-05"), "hc_05"),
            (("wifi", "wi-fi", "esp8266"), "esp8266_esp01"),
            (("pir", "hc-sr501", "motion sensor"), "pir_hc_sr501"),
            (("mq2", "mq-2", "gas sensor"), "mq2_gas_sensor"),
            (("bmp280", "pressure sensor"), "bmp280_i2c"),
            (("mpu6050", "gyro", "accelerometer"), "mpu6050_i2c"),
            (("ds18b20",), "ds18b20_temp"),
            (("potentiometer", "pot "), "potentiometer_10k"),
            (("rgb led",), "rgb_led_5mm"),
            (("rain sensor",), "rain_sensor_module"),
            (("sound sensor",), "sound_sensor_module"),
            (("flame sensor",), "flame_sensor_module"),
            (("l298n", "4-wheel", "4 wheel", "rover", "robot car"), "l298n_driver"),
            (("manual override", "push button", "button"), "push_button"),
        ]
        for keywords, cid in explicit_map:
            if cid in ALLOWED_COMPONENT_IDS and any(k in pl for k in keywords) and cid not in valid_ids:
                if cid == "lcd_16x2_i2c" and "lcd_16x2_parallel" in valid_ids:
                    continue
                valid_ids.append(cid)
        # Ensure LED always has a series resistor and LDR always has a 10k pull-down
        if "led_5mm_yellow" in valid_ids and not any(r in valid_ids for r in ("resistor_220", "resistor_330")):
            valid_ids.append("resistor_220")
        if "ldr_gl5528" in valid_ids and "resistor_10k" not in valid_ids:
            valid_ids.append("resistor_10k")
        if not valid_ids:
            valid_ids = baseline["selected_component_ids"]

        reqs = []
        for i, r in enumerate(parsed.get("requirements", []), start=1):
            cat = r.get("category", "functional")
            if cat not in ("functional", "sensing", "actuation", "display", "control", "power", "safety"):
                cat = "functional"
            reqs.append(
                HPSRequirement(
                    id=f"REQ-{i:02d}",
                    category=cat,
                    description=str(r.get("description", ""))[:300],
                    source="prompt",
                ).model_dump()
            )
        rules = []
        for i, rl in enumerate(parsed.get("functional_rules", []), start=1):
            rules.append(
                HPSFunctionalRule(
                    id=f"RULE-{i:02d}",
                    trigger=str(rl.get("trigger", "Loop"))[:200],
                    condition=str(rl.get("condition", "Always"))[:200],
                    action=str(rl.get("action", "Update output"))[:250],
                ).model_dump()
            )

        merged = {
            "name": str(parsed.get("name") or baseline["name"])[:120],
            "description": str(parsed.get("description") or baseline["description"])[:280],
            "selected_component_ids": list(dict.fromkeys(valid_ids)),
            "requirements": reqs or baseline["requirements"],
            "functional_rules": rules or baseline["functional_rules"],
            "clarification_questions": [],
            "assumptions": [str(a) for a in parsed.get("assumptions", [])][:8] or baseline["assumptions"],
        }
        return merged, resp.provider, resp.model
    except Exception:
        return baseline, "deterministic-fallback", "rule-engine"
