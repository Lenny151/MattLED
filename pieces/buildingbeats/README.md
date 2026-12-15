# Building Beats (DJ table)

Raspberry Pi sampler (pygame -> PulseAudio -> JamesDSP sink -> headphone jack -> amp) with
reed-switch pads and genre buttons, plus an ESP32 running MattLED for the lights.

## Audio link (wired, no WiFi)

The Pi streams raw pre-EQ PCM to the ESP32:

    parec -d JamesDSP.monitor --format=s16le --rate=22050 --channels=1

out of the Pi UART (GPIO 14 TX) at 921600 baud into ESP32 UART2. A new AudioSource class in
the audioreactive usermod reads it, with no WLED core changes. USB stays connected for JSON
mode changes and flashing. Pi and ESP32 already share a ground.

- The reed switch currently on Pi GPIO 14 moves to GPIO 17 to free the UART.
- The night fade (5 h) runs on `amixer -M Headphone` only. pygame channel gains stay fixed,
  so the LEDs stay at full brightness and fully reactive while the room gets quieter.

## Layout

- Pi code (`dj-table-v26.py`, `djtable-uart-audio.service`) is maintained separately, not in this repo
- `piece.conf`: build env, device name and flash size for `tools/flash.sh`
- `firmware/`: staged images (created by `tools/flash.sh --piece buildingbeats --stage`)

## Still open

- ESP32 board: ESP32-WROOM-32, 4 MB (identified 2026-12-15). Pi TX is wired to RX2 (GPIO 16); the LEDs must use another pin (not WLED's default GPIO 16)
- Bench test of the link (tone, sample and error counts) before the full build
