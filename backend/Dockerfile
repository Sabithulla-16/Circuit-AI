FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    tar \
    ngspice \
    && rm -rf /var/lib/apt/lists/*

# Install official Arduino CLI Linux x64 binary directly (fails loudly if download/extract fails)
RUN curl -fsSL https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Linux_64bit.tar.gz \
    | tar -xz -C /usr/local/bin arduino-cli \
    && chmod +x /usr/local/bin/arduino-cli \
    && arduino-cli version \
    && arduino-cli core update-index \
    && arduino-cli core install arduino:avr \
    && arduino-cli lib install \
      "LiquidCrystal I2C" \
      "LiquidCrystal" \
      "DHT sensor library" \
      "Adafruit SSD1306" \
      "Adafruit GFX Library" \
      "Adafruit BMP280 Library" \
      "Adafruit MPU6050" \
      "Adafruit Unified Sensor" \
      "OneWire" \
      "DallasTemperature" \
      "Servo"

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
