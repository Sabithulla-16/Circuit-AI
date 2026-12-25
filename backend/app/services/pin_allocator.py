from __future__ import annotations

from typing import Dict, List

from app.hardware.catalogue import get_board_by_id


class PinAllocator:
    """Deterministic conflict-free pin allocator for supported Arduino boards."""

    def __init__(self, board_id: str) -> None:
        self.board = get_board_by_id(board_id)
        meta = self.board.get("metadata_json", {})
        self.i2c_pins: Dict[str, str] = meta.get("i2c_pins", {"SDA": "A4", "SCL": "A5"})
        self.pwm_pool: List[str] = [p for p in ["D9", "D6", "D5", "D10", "D11", "D3"] if p in meta.get("pwm_pins", [])]
        reserved = {"D0", "D1", "D13", self.i2c_pins["SDA"], self.i2c_pins["SCL"]}
        self.digital_pool: List[str] = [
            p for p in meta.get("digital_pins", []) if p not in reserved
        ]
        self.analog_pool: List[str] = [
            p for p in meta.get("analog_pins", []) if p not in reserved
        ]
        self.used: Dict[str, Dict[str, str]] = {}

    def _mark(self, pin: str, ref_des: str, comp_pin: str, signal: str) -> str:
        self.used[pin] = {"ref_des": ref_des, "pin": comp_pin, "signal": signal}
        return pin

    def allocate_analog(self, ref_des: str, comp_pin: str, signal: str) -> str:
        for pin in self.analog_pool:
            if pin not in self.used:
                return self._mark(pin, ref_des, comp_pin, signal)
        raise ValueError(f"No free analog pins available on {self.board['name']}")

    def allocate_pwm(self, ref_des: str, comp_pin: str, signal: str) -> str:
        for pin in self.pwm_pool:
            if pin not in self.used:
                return self._mark(pin, ref_des, comp_pin, signal)
        return self.allocate_digital(ref_des, comp_pin, signal)

    def allocate_digital(self, ref_des: str, comp_pin: str, signal: str) -> str:
        # Prefer D2..D12 before taking PWM pins unless necessary
        preferred = [p for p in self.digital_pool if p not in self.pwm_pool] + [p for p in self.digital_pool if p in self.pwm_pool]
        for pin in preferred:
            if pin not in self.used:
                return self._mark(pin, ref_des, comp_pin, signal)
        raise ValueError(f"No free digital pins available on {self.board['name']}")

    def reserve_i2c(self, ref_des: str) -> Dict[str, str]:
        sda = self.i2c_pins["SDA"]
        scl = self.i2c_pins["SCL"]
        self.used.setdefault(sda, {"ref_des": "BUS_I2C", "pin": "SDA", "signal": "i2c"})
        self.used.setdefault(scl, {"ref_des": "BUS_I2C", "pin": "SCL", "signal": "i2c"})
        return {"SDA": sda, "SCL": scl}
