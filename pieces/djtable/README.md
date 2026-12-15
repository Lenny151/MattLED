# DJ table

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

- `pi/`: the Pi sampler script (`dj-table-v25.py`) and its service files
- `piece.conf`: build env, device name and flash size for `tools/flash.sh`
- `firmware/`: staged images (created by `tools/flash.sh --piece djtable --stage`)

## Still open

- Pi model and ESP32 board (WROOM vs WROVER decides the UART2 RX pin)
- `pi/dj-table-v25.py` not yet copied into the repo
- Bench test of the link (tone, sample and error counts) before the full build
