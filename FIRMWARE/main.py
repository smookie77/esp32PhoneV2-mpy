"""Main application bootstrap for ESP32Phone."""

try:
    import uasyncio as asyncio
except ImportError:
    import asyncio

from . import config
from .apps.menu_app import MenuApp
from .apps.music_app import MusicApp
from .apps.phone_app import PhoneApp
from .apps.settings_app import SettingsApp
from .apps.sms_app import SMSApp
from .core.event_bus import EventBus
from .core.scheduler import Scheduler
from .core.service_manager import ServiceManager
from .drivers.max98357a import MAX98357A
from .drivers.pcm1809 import PCM1809
from .drivers.sim7680 import SIM7680
from .drivers.st7567 import ST7567
from .drivers.storage import StorageDriver
from .drivers.tca9555 import TCA9555
from .hal.gpio_hal import GPIOPin
from .hal.i2c_hal import I2CHAL
from .hal.i2s_hal import I2SHAL
from .hal.spi_hal import SPIHAL
from .hal.uart_hal import UARTHAL
from .services.audio_service import AudioService
from .services.display_service import DisplayService
from .services.gsm_service import GSMService
from .services.keyboard_service import KeyboardService
from .services.system_service import SystemService
from .services.wifi_service import WiFiService


def _create_display_driver(i2c_hal):
    if config.DISPLAY_MODE == "i2c":
        return ST7567(
            i2c=i2c_hal,
            mode="i2c",
            address=config.DISPLAY_I2C["address"],
            width=config.DISPLAY_I2C["width"],
            height=config.DISPLAY_I2C["height"],
        )

    spi_cfg = config.DISPLAY_SPI
    spi_hal = SPIHAL(
        spi_id=spi_cfg["id"],
        baudrate=spi_cfg["baudrate"],
        sck=spi_cfg["sck"],
        mosi=spi_cfg["mosi"],
        miso=spi_cfg["miso"],
    )
    spi_hal.init()

    dc = GPIOPin(spi_cfg["dc"], mode=GPIOPin.OUT)
    cs = GPIOPin(spi_cfg["cs"], mode=GPIOPin.OUT)
    rst = GPIOPin(spi_cfg["rst"], mode=GPIOPin.OUT)
    dc.init()
    cs.init()
    rst.init()

    return ST7567(
        spi=spi_hal,
        mode="spi",
        width=config.DISPLAY_I2C["width"],
        height=config.DISPLAY_I2C["height"],
        dc_pin=dc,
        cs_pin=cs,
        rst_pin=rst,
    )


def build_runtime():
    event_bus = EventBus(max_queue=96)
    service_manager = ServiceManager(event_bus=event_bus)
    scheduler = Scheduler(idle_sleep_ms=20)

    i2c_cfg = config.I2C_CONFIG
    i2c_hal = I2CHAL(
        bus_id=i2c_cfg["id"],
        sda=i2c_cfg["sda"],
        scl=i2c_cfg["scl"],
        freq=i2c_cfg["freq"],
    )
    i2c_hal.init()

    uart_cfg = config.UART_CONFIG
    uart_hal = UARTHAL(
        uart_id=uart_cfg["id"],
        baudrate=uart_cfg["baudrate"],
        tx=uart_cfg["tx"],
        rx=uart_cfg["rx"],
        timeout=uart_cfg["timeout"],
        rxbuf=uart_cfg["rxbuf"],
    )
    uart_hal.init()

    i2s_out_cfg = config.I2S_OUTPUT_CONFIG
    i2s_in_cfg = config.I2S_INPUT_CONFIG
    i2s_out_hal = I2SHAL(
        i2s_id=i2s_out_cfg["id"],
        mode=i2s_out_cfg["mode"],
        bits=i2s_out_cfg["bits"],
        fmt=i2s_out_cfg["format"],
        rate=i2s_out_cfg["rate"],
        ibuf=i2s_out_cfg["ibuf"],
        sck=i2s_out_cfg["sck"],
        ws=i2s_out_cfg["ws"],
        sd=i2s_out_cfg["sd"],
    )
    i2s_in_hal = I2SHAL(
        i2s_id=i2s_in_cfg["id"],
        mode=i2s_in_cfg["mode"],
        bits=i2s_in_cfg["bits"],
        fmt=i2s_in_cfg["format"],
        rate=i2s_in_cfg["rate"],
        ibuf=i2s_in_cfg["ibuf"],
        sck=i2s_in_cfg["sck"],
        ws=i2s_in_cfg["ws"],
        sd=i2s_in_cfg["sd"],
    )

    tca_driver = TCA9555(i2c=i2c_hal, address=config.TCA9555_CONFIG["address"])
    display_driver = _create_display_driver(i2c_hal)
    sim_driver = SIM7680(uart=uart_hal, event_bus=event_bus)
    dac_driver = MAX98357A(i2s=i2s_out_hal)
    adc_driver = PCM1809(i2s=i2s_in_hal)
    storage_driver = StorageDriver(config.STORAGE_PATH)

    display_service = DisplayService(display_driver, event_bus=event_bus)
    keyboard_service = KeyboardService(
        tca_driver,
        event_bus=event_bus,
        rows=config.TCA9555_CONFIG["rows"],
        cols=config.TCA9555_CONFIG["cols"],
        scan_interval_ms=config.RUNTIME_CONFIG["keyboard_scan_ms"],
    )
    gsm_service = GSMService(sim_driver, event_bus=event_bus)

    wifi_cfg = config.WIFI_CONFIG
    wifi_service = WiFiService(
        event_bus=event_bus,
        ssid=wifi_cfg["ssid"],
        password=wifi_cfg["password"],
        hostname=wifi_cfg["hostname"],
        connect_timeout_ms=wifi_cfg["connect_timeout_ms"],
        retry_interval_ms=wifi_cfg["retry_interval_ms"],
    )

    audio_service = AudioService(dac_driver, adc_driver, event_bus=event_bus)
    system_service = SystemService(event_bus=event_bus)

    for service in (
        display_service,
        keyboard_service,
        gsm_service,
        wifi_service,
        audio_service,
        system_service,
    ):
        service_manager.register(service)

    phone_app = PhoneApp(gsm_service, display_service)
    sms_app = SMSApp(gsm_service, display_service)
    music_app = MusicApp(display_service, audio_service)
    settings_app = SettingsApp(display_service, audio_service, storage_driver)

    gsm_service.on_incoming_call(phone_app.handle_incoming_call)

    menu_app = MenuApp(
        display_service,
        event_bus,
        [
            ("PHONE", phone_app),
            ("SMS", sms_app),
            ("MUSIC", music_app),
            ("SETTINGS", settings_app),
        ],
    )

    scheduler.add_task(service_manager.update_all, config.RUNTIME_CONFIG["service_update_ms"], name="service_update")
    scheduler.add_task(event_bus.process, config.RUNTIME_CONFIG["event_process_ms"], name="event_process")
    scheduler.add_task(menu_app.update, config.RUNTIME_CONFIG["app_update_ms"], name="app_update")

    return {
        "event_bus": event_bus,
        "service_manager": service_manager,
        "scheduler": scheduler,
        "menu_app": menu_app,
    }


async def start():
    runtime = build_runtime()
    await runtime["service_manager"].init_all()
    runtime["menu_app"].show_main_menu()
    await runtime["scheduler"].run_forever()


def run():
    if hasattr(asyncio, "run"):
        asyncio.run(start())
        return

    loop = asyncio.get_event_loop()
    loop.run_until_complete(start())


if __name__ == "__main__":
    run()
