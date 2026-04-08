"""Project-wide configuration for ESP32Phone V2."""

BOARD_NAME = "ESP32-S3 n16r8"

FEATURE_FLAGS = {
    "display_i2c_enabled": True,
    "display_spi_enabled": True,
    "gsm_flow_control": False,
    "keyboard_int_enabled": False,
}

DISPLAY_MODE = "i2c"  # Active wiring. Keep SPI support available.

I2C_CONFIG = {
    "id": 0,
    "sda": 9,
    "scl": 10,
    "freq": 400000,
}

UART_CONFIG = {
    "id": 1,
    "baudrate": 115200,
    "tx": 15,
    "rx": 16,
    "timeout": 0,
    "rxbuf": 2048,
}

SIM7680_PINS = {
    "ri": 17,
    "pwrkey": 18,
    "reset": 8,
}

DISPLAY_I2C = {
    "address": 0x3F,
    "width": 128,
    "height": 64,
}

DISPLAY_SPI = {
    "id": 1,
    "baudrate": 4000000,
    "sck": None,
    "mosi": None,
    "miso": None,
    "cs": None,
    "dc": None,
    "rst": None,
}

TCA9555_CONFIG = {
    "address": 0x20,
    "rows": [0, 1, 2, 3, 4, 5, 6],
    "cols": [8, 9, 10],
    "int_pin": None,
}

I2S_OUTPUT_CONFIG = {
    "id": 0,
    "mode": "tx",
    "bits": 16,
    "format": "mono",
    "rate": 16000,
    "ibuf": 4096,
    "sck": 5,
    "ws": 4,
    "sd": 6,
}

I2S_INPUT_CONFIG = {
    "id": 1,
    "mode": "rx",
    "bits": 16,
    "format": "mono",
    "rate": 16000,
    "ibuf": 4096,
    "sck": 5,
    "ws": 4,
    "sd": 7,
}

WIFI_CONFIG = {
    "ssid": "",
    "password": "",
    "hostname": "esp32phone",
    "connect_timeout_ms": 12000,
    "retry_interval_ms": 15000,
}

RUNTIME_CONFIG = {
    "service_update_ms": 20,
    "event_process_ms": 10,
    "app_update_ms": 40,
    "keyboard_scan_ms": 25,
}

STORAGE_PATH = "/esp32phone_settings.json"
