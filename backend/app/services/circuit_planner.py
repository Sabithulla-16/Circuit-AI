from __future__ import annotations

from typing import Dict, List, Tuple

from app.hardware.catalogue import get_board_by_id
from app.schemas.hps import (
    HPSComponent,
    HPSConnection,
    HPSFirmwareConfig,
    HPSPowerRequirements,
    HPSSimulationConfig,
)
from app.services.pin_allocator import PinAllocator


def plan_circuit(
    board_id: str,
    components: List[HPSComponent],
) -> Tuple[
    List[HPSConnection],
    Dict[str, Dict[str, str]],
    HPSPowerRequirements,
    HPSFirmwareConfig,
    HPSSimulationConfig,
]:
    """Deterministically plan electrical connections, pin allocations, power budget, and firmware pin defs."""
    board = get_board_by_id(board_id)
    allocator = PinAllocator(board_id)
    connections: List[HPSConnection] = []
    pin_defs: Dict[str, str] = {}
    libraries: List[str] = []
    conn_idx = 1

    def add_conn(
        net: str,
        from_ref: str,
        from_pin: str,
        to_ref: str,
        to_pin: str,
        sig: str,
        color: str,
        notes: str = "",
    ) -> None:
        nonlocal conn_idx
        connections.append(
            HPSConnection(
                id=f"NET-{conn_idx:02d}",
                net_name=net,
                from_ref=from_ref,
                from_pin=from_pin,
                to_ref=to_ref,
                to_pin=to_pin,
                signal_type=sig,  # type: ignore[arg-type]
                wire_color=color,
                notes=notes,
            )
        )
        conn_idx += 1

    by_id = {c.component_id: c for c in components}
    resistor_10k = next((c for c in components if c.component_id == "resistor_10k"), None)
    resistor_led = next((c for c in components if c.component_id in ("resistor_220", "resistor_330")), None)
    relay_comp = next((c for c in components if c.component_id == "relay_module_5v"), None)

    for comp in components:
        if comp.category == "board":
            continue

        cid = comp.component_id
        ref = comp.ref_des

        if cid == "ldr_gl5528":
            pin = allocator.allocate_analog(ref, "PIN2", "analog")
            add_conn("VCC_5V", "U1", "5V", ref, "PIN1", "power", "#ef4444", "Supply 5V to top of LDR divider")
            add_conn("LDR_SENSE", ref, "PIN2", "U1", pin, "analog", "#f59e0b", "Voltage divider midpoint to ADC")
            if resistor_10k:
                add_conn("LDR_SENSE", ref, "PIN2", resistor_10k.ref_des, "1", "passive", "#f59e0b", "10kΩ pull-down junction")
                add_conn("GND", resistor_10k.ref_des, "2", "U1", "GND", "ground", "#64748b", "Pull-down reference to ground")
            pin_defs["LDR_PIN"] = pin

        elif cid == "led_5mm_yellow":
            pin = allocator.allocate_pwm(ref, "A", "pwm")
            if resistor_led:
                add_conn("LED_DRIVE", "U1", pin, resistor_led.ref_des, "1", "pwm", "#22c55e", f"MCU output to {resistor_led.value or '220Ω'} resistor")
                add_conn("LED_ANODE", resistor_led.ref_des, "2", ref, "A", "passive", "#22c55e", "Current-limited drive to LED anode")
            else:
                add_conn("LED_DRIVE", "U1", pin, ref, "A", "pwm", "#22c55e", "Direct drive (warning: resistor missing)")
            add_conn("GND", ref, "K", "U1", "GND", "ground", "#64748b", "LED cathode return to ground")
            pin_defs["LED_PIN"] = pin

        elif cid == "soil_moisture_module":
            pin = allocator.allocate_analog(ref, "AOUT", "analog")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444", "5V supply to soil sensor module")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b", "Ground return")
            add_conn("SOIL_AOUT", ref, "AOUT", "U1", pin, "analog", "#eab308", "Analog soil moisture reading")
            pin_defs["SOIL_SENSOR_PIN"] = pin

        elif cid == "hc_sr04":
            trig = allocator.allocate_digital(ref, "TRIG", "digital")
            echo = allocator.allocate_digital(ref, "ECHO", "digital")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("US_TRIG", "U1", trig, ref, "TRIG", "digital", "#38bdf8", "10µs trigger pulse")
            add_conn("US_ECHO", ref, "ECHO", "U1", echo, "digital", "#818cf8", "Echo pulse width input")
            pin_defs["TRIG_PIN"] = trig
            pin_defs["ECHO_PIN"] = echo

        elif cid == "ir_obstacle_sensor":
            pin = allocator.allocate_digital(ref, "OUT", "digital")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("IR_OUT", ref, "OUT", "U1", pin, "digital", "#06b6d4")
            pin_defs["IR_SENSOR_PIN"] = pin

        elif cid in ("dht11", "dht22"):
            pin = allocator.allocate_digital(ref, "DATA", "digital")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("DHT_DATA", ref, "DATA", "U1", pin, "digital", "#14b8a6")
            pin_defs["DHT_PIN"] = pin
            libraries.append("DHT sensor library")

        elif cid == "relay_module_5v":
            pin = allocator.allocate_digital(ref, "IN", "digital")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("RELAY_CTRL", "U1", pin, ref, "IN", "digital", "#f97316", "Relay control trigger")
            pin_defs["RELAY_PIN"] = pin

        elif cid == "dc_motor_5v":
            if relay_comp:
                add_conn("PUMP_SW_POS", relay_comp.ref_des, "NO", ref, "POS", "power", "#fb923c", "Switched external supply via relay NO contact")
                add_conn("GND", ref, "NEG", "U1", "GND", "ground", "#64748b", "Pump return (common ground)")
            elif "l298n_driver" in by_id:
                drv = by_id["l298n_driver"]
                add_conn("MOTOR_A_POS", drv.ref_des, "OUT1", ref, "POS", "power", "#fb923c")
                add_conn("MOTOR_A_NEG", drv.ref_des, "OUT2", ref, "NEG", "power", "#94a3b8")

        elif cid == "l298n_driver":
            in1 = allocator.allocate_digital(ref, "IN1", "digital")
            in2 = allocator.allocate_digital(ref, "IN2", "digital")
            ena = allocator.allocate_pwm(ref, "ENA", "pwm")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b", "Common logic ground required")
            add_conn("MOTOR_IN1", "U1", in1, ref, "IN1", "digital", "#a855f7")
            add_conn("MOTOR_IN2", "U1", in2, ref, "IN2", "digital", "#c084fc")
            add_conn("MOTOR_ENA", "U1", ena, ref, "ENA", "pwm", "#22c55e")
            pin_defs["MOTOR_IN1_PIN"] = in1
            pin_defs["MOTOR_IN2_PIN"] = in2
            pin_defs["MOTOR_ENA_PIN"] = ena

        elif cid == "servo_sg90":
            pin = allocator.allocate_pwm(ref, "SIG", "pwm")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444", "Use external 5V supply if servo stalls under load")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("SERVO_PWM", "U1", pin, ref, "SIG", "pwm", "#22c55e")
            pin_defs["SERVO_PIN"] = pin
            libraries.append("Servo")

        elif cid == "buzzer_active_5v":
            pin = allocator.allocate_digital(ref, "POS", "digital")
            add_conn("BUZZER_CTRL", "U1", pin, ref, "POS", "digital", "#f43f5e")
            add_conn("GND", ref, "NEG", "U1", "GND", "ground", "#64748b")
            pin_defs["BUZZER_PIN"] = pin

        elif cid in ("lcd_16x2_i2c", "oled_ssd1306_i2c"):
            i2c = allocator.reserve_i2c(ref)
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("I2C_SDA", "U1", i2c["SDA"], ref, "SDA", "i2c", "#38bdf8", "Shared I2C data line")
            add_conn("I2C_SCL", "U1", i2c["SCL"], ref, "SCL", "i2c", "#818cf8", "Shared I2C clock line")
            pin_defs["I2C_SDA_PIN"] = i2c["SDA"]
            pin_defs["I2C_SCL_PIN"] = i2c["SCL"]
            if cid == "lcd_16x2_i2c":
                libraries.append("LiquidCrystal I2C")
            else:
                libraries.extend(["Adafruit SSD1306", "Adafruit GFX Library"])

        elif cid == "push_button":
            pin = allocator.allocate_digital(ref, "PIN1", "digital")
            add_conn("MANUAL_BTN", ref, "PIN1", "U1", pin, "digital", "#a78bfa", "Use internal INPUT_PULLUP in firmware")
            add_conn("GND", ref, "PIN2", "U1", "GND", "ground", "#64748b")
            pin_defs["MANUAL_BTN_PIN"] = pin

        elif cid == "capacitor_100uf":
            add_conn("VCC_5V", "U1", "5V", ref, "+", "power", "#ef4444", "Bulk rail decoupling capacitor (+)")
            add_conn("GND", ref, "-", "U1", "GND", "ground", "#64748b", "Bulk rail decoupling capacitor (-)")

        elif cid == "hc_05":
            rx = allocator.allocate_digital(ref, "TXD", "uart")
            tx = allocator.allocate_digital(ref, "RXD", "uart")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("BT_RX", ref, "TXD", "U1", rx, "uart", "#38bdf8")
            add_conn("BT_TX", "U1", tx, ref, "RXD", "uart", "#fbbf24", "Use 1kΩ/2kΩ voltage divider to protect 3.3V RX")
            pin_defs["BT_RX_PIN"] = rx
            pin_defs["BT_TX_PIN"] = tx
            libraries.append("SoftwareSerial")

        elif cid == "esp8266_esp01":
            rx = allocator.allocate_digital(ref, "TX", "uart")
            tx = allocator.allocate_digital(ref, "RX", "uart")
            add_conn("VCC_3V3", "U1", "3V3", ref, "VCC", "power", "#f97316", "Warning: ESP8266 peaks at 250mA — use external 3.3V regulator")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("WIFI_RX", ref, "TX", "U1", rx, "uart", "#38bdf8")
            add_conn("WIFI_TX", "U1", tx, ref, "RX", "uart", "#fbbf24", "Use 3.3V level shifter on 5V TX")
            pin_defs["WIFI_RX_PIN"] = rx
            pin_defs["WIFI_TX_PIN"] = tx
            libraries.append("SoftwareSerial")

        elif cid in ("pir_hc_sr501", "sound_sensor_module", "flame_sensor_module"):
            pin = allocator.allocate_digital(ref, "OUT", "digital")
            key_prefix = "PIR" if "pir" in cid else ("SOUND" if "sound" in cid else "FLAME")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn(f"{key_prefix}_OUT", ref, "OUT", "U1", pin, "digital", "#06b6d4")
            pin_defs[f"{key_prefix}_PIN"] = pin

        elif cid in ("mq2_gas_sensor", "rain_sensor_module"):
            pin = allocator.allocate_analog(ref, "AOUT", "analog")
            key_prefix = "MQ2_GAS" if "mq2" in cid else "RAIN"
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn(f"{key_prefix}_AOUT", ref, "AOUT", "U1", pin, "analog", "#f59e0b")
            pin_defs[f"{key_prefix}_PIN"] = pin

        elif cid == "potentiometer_10k":
            pin = allocator.allocate_analog(ref, "WIPER", "analog")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("POT_WIPER", ref, "WIPER", "U1", pin, "analog", "#eab308")
            pin_defs["POT_PIN"] = pin

        elif cid == "ds18b20_temp":
            pin = allocator.allocate_digital(ref, "DQ", "digital")
            add_conn("VCC_5V", "U1", "5V", ref, "VCC", "power", "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("ONEWIRE_DQ", ref, "DQ", "U1", pin, "digital", "#14b8a6", "Add 4.7kΩ pull-up resistor between DQ and 5V")
            pin_defs["DS18B20_PIN"] = pin
            libraries.extend(["OneWire", "DallasTemperature"])

        elif cid in ("bmp280_i2c", "mpu6050_i2c"):
            i2c = allocator.reserve_i2c(ref)
            rail = "3V3" if cid == "bmp280_i2c" else "5V"
            add_conn(f"VCC_{rail}", "U1", rail, ref, "VCC", "power", "#f97316" if rail == "3V3" else "#ef4444")
            add_conn("GND", ref, "GND", "U1", "GND", "ground", "#64748b")
            add_conn("I2C_SDA", "U1", i2c["SDA"], ref, "SDA", "i2c", "#38bdf8", "Shared I2C data line")
            add_conn("I2C_SCL", "U1", i2c["SCL"], ref, "SCL", "i2c", "#818cf8", "Shared I2C clock line")
            pin_defs["I2C_SDA_PIN"] = i2c["SDA"]
            pin_defs["I2C_SCL_PIN"] = i2c["SCL"]
            if cid == "bmp280_i2c":
                libraries.extend(["Adafruit BMP280 Library", "Adafruit Unified Sensor"])
            else:
                libraries.extend(["Adafruit MPU6050", "Adafruit Unified Sensor"])

        elif cid == "rgb_led_5mm":
            r_pin = allocator.allocate_pwm(ref, "R", "pwm")
            g_pin = allocator.allocate_pwm(ref, "G", "pwm")
            b_pin = allocator.allocate_pwm(ref, "B", "pwm")
            if resistor_led:
                add_conn("RGB_R_DRV", "U1", r_pin, resistor_led.ref_des, "1", "pwm", "#ef4444", f"Red channel via {resistor_led.value or '220Ω'} resistor")
                add_conn("RGB_R", resistor_led.ref_des, "2", ref, "R", "passive", "#ef4444", "Current-limited Red anode")
            else:
                add_conn("RGB_R", "U1", r_pin, ref, "R", "pwm", "#ef4444", "Add 220Ω series resistor on Red")
            add_conn("RGB_G", "U1", g_pin, ref, "G", "pwm", "#22c55e", "Add 220Ω series resistor on Green")
            add_conn("RGB_B", "U1", b_pin, ref, "B", "pwm", "#38bdf8", "Add 220Ω series resistor on Blue")
            add_conn("GND", ref, "K", "U1", "GND", "ground", "#64748b", "Common cathode to GND")
            pin_defs["RGB_R_PIN"] = r_pin
            pin_defs["RGB_G_PIN"] = g_pin
            pin_defs["RGB_B_PIN"] = b_pin

    # Power budget
    typ_ma = sum(c.typical_current_ma for c in components)
    peak_ma = sum(c.max_current_ma for c in components if c.category != "board") + 50.0
    max_5v = float(board["max_5v_rail_ma"])
    ext_recommended = peak_ma > (max_5v * 0.75) or "dc_motor_5v" in by_id or "servo_sg90" in by_id
    ext_reason = None
    if ext_recommended:
        ext_reason = (
            f"Estimated peak load ({peak_ma:.0f} mA) or inductive actuator detected; "
            f"use a dedicated regulated external 5V supply with common ground."
        )

    power = HPSPowerRequirements(
        logic_voltage=float(board["logic_voltage"]),
        estimated_typical_ma=round(typ_ma, 1),
        estimated_peak_ma=round(peak_ma, 1),
        board_5v_limit_ma=max_5v,
        external_supply_recommended=ext_recommended,
        external_supply_reason=ext_reason,
    )

    firmware_cfg = HPSFirmwareConfig(
        board_fqbn=board["fqbn"],
        libraries=list(dict.fromkeys(libraries)),
        pin_definitions=pin_defs,
        thresholds={"ldr_dark": 400, "ldr_hysteresis": 40, "soil_dry_pct": 35, "soil_wet_pct": 55},
        serial_baud=9600,
        notes=[f"Generated strictly from HPS pin assignments for {board['name']}."],
    )

    # Honest simulation capability classification
    sim_parts: List[str] = []
    unsupported: List[str] = []
    limitations: List[str] = [
        "ngspice simulates analog/discrete subcircuits only; Arduino ATmega firmware execution is not emulated."
    ]
    if "ldr_gl5528" in by_id:
        sim_parts.append("LDR + 10kΩ voltage divider (dark-to-bright resistance sweep)")
    if "led_5mm_yellow" in by_id:
        sim_parts.append("LED + current-limiting resistor drive stage")
    for c in components:
        if c.category != "board" and c.simulation_support == "unsupported":
            unsupported.append(c.name)
    if unsupported:
        limitations.append(f"Unsupported modules excluded from SPICE: {', '.join(unsupported)}.")

    if sim_parts and not unsupported:
        support_level = "supported"
    elif sim_parts:
        support_level = "partial"
    else:
        support_level = "unsupported"

    sim_cfg = HPSSimulationConfig(
        engine="ngspice",
        support_level=support_level,  # type: ignore[arg-type]
        simulatable_subcircuits=sim_parts,
        unsupported_components=unsupported,
        limitations=limitations,
    )

    return connections, allocator.used, power, firmware_cfg, sim_cfg
