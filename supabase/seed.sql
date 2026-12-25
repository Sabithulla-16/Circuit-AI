-- Note: Hardware catalogue seeding is also performed idempotently by the FastAPI backend
-- on startup via `backend/app/hardware/seed.py`.
-- Run this SQL file if you wish to inspect or pre-seed the primary Arduino boards manually.

insert into public.boards (id, name, platform, fqbn, mcu, operating_voltage, logic_voltage, max_pin_current_ma, recommended_pin_current_ma, max_5v_rail_ma, max_3v3_rail_ma, verification_status)
values
  ('arduino_uno_r3', 'Arduino Uno R3', 'arduino', 'arduino:avr:uno', 'ATmega328P', 5.0, 5.0, 40.0, 20.0, 500.0, 50.0, 'verified'),
  ('arduino_nano_classic', 'Arduino Nano Classic', 'arduino', 'arduino:avr:nano', 'ATmega328P', 5.0, 5.0, 40.0, 20.0, 500.0, 50.0, 'verified'),
  ('arduino_mega_2560', 'Arduino Mega 2560', 'arduino', 'arduino:avr:mega', 'ATmega2560', 5.0, 5.0, 40.0, 20.0, 500.0, 50.0, 'verified'),
  ('arduino_leonardo', 'Arduino Leonardo', 'arduino', 'arduino:avr:leonardo', 'ATmega32U4', 5.0, 5.0, 40.0, 20.0, 500.0, 50.0, 'verified')
on conflict (id) do nothing;
