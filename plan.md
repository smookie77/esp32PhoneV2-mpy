## Plan: ESP32Phone MicroPython Layered Rewrite

Migrate the current minimal MicroPython workspace into a new nested esp32phone project that mirrors your target layered architecture, while prioritizing working infrastructure first: HAL + core + SIM7680/ST7567/TCA9555 + key services, with Menu/Settings plus basic Phone/SMS behavior functional in the first pass. The plan uses a non-blocking uasyncio-driven scheduler, keeps services hardware-agnostic, and preserves an optional compatibility path for ST7567 I2C while keeping SPI support in the driver abstraction.

**Steps**
1. Phase 1 - Project skeleton and configuration foundation.
2. Create /home/smookie/src/esp32PhoneV2-mpy/esp32phone with boot.py, main.py, config.py and package folders hal, drivers, services, core, apps, gui. Include __init__.py where needed for stable imports. This step blocks all other steps.
3. Implement config.py as the single source of truth for board profile, pins, bus settings, and feature flags.
4. Add confirmed hardware map: SIM7680 TX15 RX16 RI17 KEY18 RST8; display I2C SDA9 SCL10; TCA9555 on same I2C with no INT; audio LRCLK4 BCLK5 DAC_DIN6 ADC_DOUT7, no MCLK. Mark modem flow control as disabled and RI as optional event input.
5. Add display mode configuration with both I2C active path and SPI placeholders to preserve future migration flexibility.

6. Phase 2 - HAL layer (thin wrappers only).
7. Build hal/uart_hal.py, spi_hal.py, i2c_hal.py, i2s_hal.py, gpio_hal.py as strict adapters around MicroPython machine APIs with no business logic. Depends on 1-5.
8. Standardize HAL interfaces for init, read/write, and availability checks so drivers can remain unit-testable with injected mocks.
9. Add lightweight timeout-safe, non-blocking read primitives (poll + return partial/none) so no HAL call enforces long sleeps.

10. Phase 3 - Core runtime (uasyncio scheduler + service orchestration).
11. Implement core/event_bus.py with subscribe, unsubscribe, emit, and bounded event queue behavior.
12. Implement core/service_manager.py with register, init_all, update_all, and lifecycle state tracking inspired by original service_start/service_stop/service_get_status semantics.
13. Implement core/scheduler.py as a uasyncio-backed cooperative scheduler with interval tasks and jitter-safe timing, returning control every loop tick. Depends on 11-12.
14. Define task ownership: scheduler drives periodic service update calls; apps run via service calls/events, not blocking loops.

15. Phase 4 - Driver layer (chip logic).
16. Implement drivers/tca9555.py first, including cached state, changed pin detection, and read_pin/read_pins APIs. Depends on HAL and core event concepts.
17. Implement drivers/st7567.py with framebuffer-first rendering and update batching. Enable I2C backend now and keep SPI backend interface-compatible for later enablement. No direct per-call hardware flush in text/pixel helpers.
18. Implement drivers/sim7680.py as an asynchronous AT engine: command queue, timeout tracking, incremental UART parsing, URC detection, and non-blocking update cycle. Expose dial, answer, hangup, send_sms, list/read/delete SMS, attach/PDP/http_get stubs where network path is not yet validated.
19. Implement drivers/max98357a.py and drivers/pcm1809.py as I2S adapters with start/stop, write/read, and volume/input-level hooks.
20. Implement drivers/storage.py for persistent settings/state used by settings and network services.

21. Phase 5 - Services layer (system logic only).
22. Implement services/keyboard_service.py using tca9555 changed-state logic for press/release/hold event generation without busy waiting.
23. Implement services/display_service.py to own UI frame composition requests and controlled refresh cadence.
24. Implement services/gsm_service.py around sim7680 driver update loop with readiness/signal tracking and callbacks for incoming call/SMS URCs.
25. Implement services/wifi_service.py as non-blocking state machine (idle, connecting, connected, failed, retrying) with no blocking sleeps.
26. Implement services/audio_service.py and services/system_service.py for audio path control and global health/status reporting.
27. Ensure all service-to-service communication uses core/event_bus.py or explicit service API calls, never direct HAL access.

28. Phase 6 - GUI and Apps (first-pass functional UX).
29. Implement gui/ui_core.py and gui/screens.py for shared rendering primitives, menu lists, status bar, and view transitions.
30. Implement apps/menu_app.py and apps/settings_app.py as fully functional first-pass apps.
31. Implement apps/phone_app.py and apps/sms_app.py with basic working flows: dial/hangup and compose/send/list/read SMS integrated through gsm_service.
32. Implement apps/music_app.py as scaffold (launch/view/control shell) with playback hooks wired to audio_service but optional stream backend marked as deferred.
33. Keep app logic event-driven; no infinite app loops and no direct driver calls from apps.

34. Phase 7 - Bootstrap and integration.
35. Build esp32phone/main.py initialization sequence: HAL setup, driver construction, service initialization, service registration, scheduler task registration, and main uasyncio run loop.
36. Build esp32phone/boot.py for minimal boot policy (GC tuning, safe-mode checks, import handoff).
37. Add top-level compatibility entrypoints in existing root boot.py and main.py to delegate to esp32phone package startup so current flashing workflow still works.

38. Phase 8 - Verification and hardening.
39. Add host-side smoke checks for imports and module wiring (where possible) and on-device diagnostics screens/logs.
40. Validate non-blocking behavior by forcing modem/wifi failures and confirming scheduler remains responsive.
41. Validate keypad event correctness (press/release/hold) and absence of missed transitions despite no INT line.
42. Validate display refresh path uses framebuffer + explicit refresh, avoiding per-draw transfer overhead.
43. Validate GSM basics end-to-end: AT, SIM status, signal, network register, outgoing call, incoming call event, SMS send/read/delete.
44. Validate audio output/input start-stop and basic sample path on configured I2S pins.
45. Validate persistence: settings survive reboot and startup remains stable under missing peripherals.

**Relevant files**
- /home/smookie/src/esp32PhoneV2-mpy/main.py - keep as launcher shim into nested esp32phone package.
- /home/smookie/src/esp32PhoneV2-mpy/boot.py - keep as launcher shim into nested esp32phone package.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/config.py - authoritative board and feature configuration.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/core/service_manager.py - service lifecycle and status model.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/core/event_bus.py - cross-module event communication.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/core/scheduler.py - uasyncio cooperative task runtime.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/drivers/sim7680.py - async AT engine and URC parser.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/drivers/st7567.py - framebuffer display driver with I2C active path and SPI compatibility path.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/drivers/tca9555.py - keypad GPIO expander logic with change tracking.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/services/gsm_service.py - telephony/SMS orchestration and callbacks.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/services/keyboard_service.py - key event model.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/services/display_service.py - frame orchestration and redraw scheduling.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/apps/menu_app.py - primary navigation app.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/apps/settings_app.py - configurable system settings UI.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/apps/phone_app.py - basic call flow app.
- /home/smookie/src/esp32PhoneV2-mpy/esp32phone/apps/sms_app.py - basic SMS flow app.

**Verification**
1. Import and boot verification on device: confirm startup reaches scheduler loop and all registered services report initialized or degraded states without hard crash.
2. Responsiveness verification: force modem unavailable and wrong Wi-Fi credentials, then confirm UI input and scheduler ticks continue.
3. Display verification: ensure draw operations only affect framebuffer until explicit refresh, with acceptable update latency.
4. Keypad verification: confirm press/release/hold events are emitted correctly from matrix transitions over TCA9555 without interrupt pin.
5. GSM verification: AT handshake, IMEI read, SIM state, signal quality, network state, call dial/hangup, incoming-call event, SMS send/read/delete.
6. Architecture verification: static review that apps do not call drivers directly, and services do not call HAL directly.
7. Persistence verification: modify settings, reboot, and confirm storage-backed values are restored.
8. Audio verification: start/stop output and input streams on configured I2S pins; verify no scheduler starvation during audio activity.

**Decisions**
- Chosen scope: robust scaffold first, with Menu/Settings fully functional and basic Phone/SMS functional in first pass.
- Chosen layout: nested /esp32phone project inside current workspace.
- Chosen runtime: uasyncio-based cooperative scheduling.
- Display decision: I2C is active wiring now; keep SPI-compatible API path in driver for future enablement.
- Modem decision: no RTS/CTS in first pass, RI optional on GPIO17.
- Included: HAL/drivers/services/core/gui/apps structure and non-blocking architecture.
- Excluded in first pass: full music streaming backend and advanced GSM data stack optimization beyond stable baseline APIs.

**Further Considerations**
1. SIM7680 power-up sequencing can be board-specific (KEY pulse timing and RST behavior). Recommendation: define timings in config.py and validate with one hardware diagnostic task before full call/SMS flows.
2. ST7567 over I2C can be slower for full-screen redraws. Recommendation: keep dirty-region tracking hook in display_service to reduce transfer volume if UI flicker appears.
3. Without keypad INT, scan interval tuning is critical. Recommendation: start around 20-30 ms and tune for missed keys vs. CPU usage during integration.
