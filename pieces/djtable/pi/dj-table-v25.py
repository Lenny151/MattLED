import os
os.environ["SDL_AUDIODRIVER"] = "pulseaudio"
os.environ["PULSE_SINK"] = "JamesDSP"

import time
import gc
import threading
import subprocess
from signal import pause
import pygame.mixer
import RPi.GPIO as IO

# --- Setup ---
IO.setwarnings(False)
IO.setmode(IO.BCM)

pygame.mixer.init(48000, -16, 2, 1024)
# 17 channels total: Channels 0..15 for the 16 grid pads, Channel 16 dedicated to announcements
pygame.mixer.set_num_channels(17)


def route_to_jamesdsp():
    """Ensures this Python process's PulseAudio stream is attached to the JamesDSP sink."""
    my_pid = str(os.getpid())
    try:
        sink_inputs = subprocess.check_output(
            ["pactl", "list", "sink-inputs"],
            text=True,
            stderr=subprocess.DEVNULL
        )
        current_id = None
        for line in sink_inputs.splitlines():
            line = line.strip()
            if line.startswith("Sink Input #"):
                current_id = line.split("#")[1]
            elif f'application.process.id = "{my_pid}"' in line and current_id:
                subprocess.run(
                    ["pactl", "move-sink-input", current_id, "JamesDSP"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                print(f"[Audio] Routed stream #{current_id} to JamesDSP.")
                return
    except Exception as e:
        print(f"[Audio] Warning: Could not verify JamesDSP stream routing: {e}")


route_to_jamesdsp()

BASE_DIR = "/home/dj-table"

# ==============================================================================
# HARDCODED GENRE BLOCKS (Exact paths verified against /home/dj-table)
#
# Grid Pin Reference (4x4 Tabletop):
#   Column 1 (Beat):   GPIO 4  (Row 1), GPIO 5  (Row 2), GPIO 6  (Row 3), GPIO 7  (Row 4)
#   Column 2 (Bass):   GPIO 8  (Row 1), GPIO 9  (Row 2), GPIO 10 (Row 3), GPIO 11 (Row 4)
#   Column 3 (Melody): GPIO 12 (Row 1), GPIO 13 (Row 2), GPIO 16 (Row 3), GPIO 2  (Row 4)
#   Column 4 (FX):     GPIO 3  (Row 1), GPIO 19 (Row 2), GPIO 14 (Row 3), GPIO 21 (Row 4)
# ==============================================================================

MUSIC_BANKS = {
    "dnb": {
        "bpm": 174.0,
        "announcement": f"{BASE_DIR}/Genre samples/DnB.wav",
        "sounds": {
            # Column 1: Beat (Drums)
            4:  f"{BASE_DIR}/DnB_174BPM/Bank 1 Drums.wav",
            5:  f"{BASE_DIR}/DnB_174BPM/Bank 2 Drums.wav",
            6:  f"{BASE_DIR}/DnB_174BPM/Bank 3 Drums.wav",
            7:  f"{BASE_DIR}/DnB_174BPM/Bank 4 Drums.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/DnB_174BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/DnB_174BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/DnB_174BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/DnB_174BPM/Bank 4 Bass.wav",
            # Column 3: Melody (Breaks)
            12: f"{BASE_DIR}/DnB_174BPM/Bank 1 Breaks.wav",
            13: f"{BASE_DIR}/DnB_174BPM/Bank 2 Breaks.wav",
            16: f"{BASE_DIR}/DnB_174BPM/Bank 3 Breaks.wav",
            2:  f"{BASE_DIR}/DnB_174BPM/Bank 4 Breaks.wav",
            # Column 4: FX (Effects)
            3:  f"{BASE_DIR}/DnB_174BPM/Bank 1 Effects.wav",
            19: f"{BASE_DIR}/DnB_174BPM/Bank 2 Effects.wav",
            14: f"{BASE_DIR}/DnB_174BPM/Bank 3 Effects.wav",
            21: f"{BASE_DIR}/DnB_174BPM/Bank 4 Effects.wav",
        },
    },
    "glitch": {
        "bpm": 140.0,
        "announcement": f"{BASE_DIR}/Genre samples/Glitch.wav",
        "sounds": {
            # Column 1: Beat (Drums)
            4:  f"{BASE_DIR}/Glitch_140BPM/Bank 1 Drums.wav",
            5:  f"{BASE_DIR}/Glitch_140BPM/Bank 2 Drums.wav",
            6:  f"{BASE_DIR}/Glitch_140BPM/Bank 3 Drums.wav",
            7:  f"{BASE_DIR}/Glitch_140BPM/Bank 4 Drums.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/Glitch_140BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/Glitch_140BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/Glitch_140BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/Glitch_140BPM/Bank 4 Bass.wav",
            # Column 3: Melody
            12: f"{BASE_DIR}/Glitch_140BPM/Bank 1 Melody.wav",
            13: f"{BASE_DIR}/Glitch_140BPM/Bank 2 Melody.wav",
            16: f"{BASE_DIR}/Glitch_140BPM/Bank 3 Melody.wav",
            2:  f"{BASE_DIR}/Glitch_140BPM/Bank 4 Melody.wav",
            # Column 4: FX
            3:  f"{BASE_DIR}/Glitch_140BPM/Bank 1 FX.wav",
            19: f"{BASE_DIR}/Glitch_140BPM/Bank 2 FX.wav",
            14: f"{BASE_DIR}/Glitch_140BPM/Bank 3 FX.wav",
            21: f"{BASE_DIR}/Glitch_140BPM/Bank 4 FX.wav",
        },
    },
    "house": {
        "bpm": 128.0,
        "announcement": f"{BASE_DIR}/Genre samples/House.wav",
        "sounds": {
            # Column 1: Beat (Drums)
            4:  f"{BASE_DIR}/House_128BPM/Bank 1 Drums.wav",
            5:  f"{BASE_DIR}/House_128BPM/Bank 2 Drums.wav",
            6:  f"{BASE_DIR}/House_128BPM/Bank 3 Drums.wav",
            7:  f"{BASE_DIR}/House_128BPM/Bank 4 Drums.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/House_128BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/House_128BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/House_128BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/House_128BPM/Bank 4 Bass.wav",
            # Column 3: Melody
            12: f"{BASE_DIR}/House_128BPM/Bank 1 Melody.wav",
            13: f"{BASE_DIR}/House_128BPM/Bank 2 Melody.wav",
            16: f"{BASE_DIR}/House_128BPM/Bank 3 Melody.wav",
            2:  f"{BASE_DIR}/House_128BPM/Bank 4 Melody.wav",
            # Column 4: FX
            3:  f"{BASE_DIR}/House_128BPM/Bank 1 FX.wav",
            19: f"{BASE_DIR}/House_128BPM/Bank 2 FX.wav",
            14: f"{BASE_DIR}/House_128BPM/Bank 3 FX.wav",
            21: f"{BASE_DIR}/House_128BPM/Bank 4 FX.wav",
        },
    },
    "leftfield": {
        "bpm": 140.0,
        "announcement": f"{BASE_DIR}/Genre samples/Leftfield.wav",
        "sounds": {
            # Column 1: Beat (Drums)
            4:  f"{BASE_DIR}/Leftfield_140BPM/Bank 1 Drums.wav",
            5:  f"{BASE_DIR}/Leftfield_140BPM/Bank 2 Drums.wav",
            6:  f"{BASE_DIR}/Leftfield_140BPM/Bank 3 Drums.wav",
            7:  f"{BASE_DIR}/Leftfield_140BPM/Bank 4 Drums.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/Leftfield_140BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/Leftfield_140BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/Leftfield_140BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/Leftfield_140BPM/Bank 4 Bass.wav",
            # Column 3: Melody (Sub-Bass)
            12: f"{BASE_DIR}/Leftfield_140BPM/Bank 1 Sub-Bass.wav",
            13: f"{BASE_DIR}/Leftfield_140BPM/Bank 2 Sub-Bass.wav",
            16: f"{BASE_DIR}/Leftfield_140BPM/Bank 3 Sub-Bass.wav",
            2:  f"{BASE_DIR}/Leftfield_140BPM/Bank 4 Sub-Bass.wav",
            # Column 4: FX
            3:  f"{BASE_DIR}/Leftfield_140BPM/Bank 1 FX.wav",
            19: f"{BASE_DIR}/Leftfield_140BPM/Bank 2 FX.wav",
            14: f"{BASE_DIR}/Leftfield_140BPM/Bank 3 FX.wav",
            21: f"{BASE_DIR}/Leftfield_140BPM/Bank 4 FX.wav",
        },
    },
    "lofi": {
        "bpm": 90.0,
        "announcement": f"{BASE_DIR}/Genre samples/Lo Fi.wav",
        "sounds": {
            # Column 1: Beat (Breaks)
            4:  f"{BASE_DIR}/Lofi_90BPM/Bank 1 Breaks.wav",
            5:  f"{BASE_DIR}/Lofi_90BPM/Bank 2 Breaks.wav",
            6:  f"{BASE_DIR}/Lofi_90BPM/Bank 3 Breaks.wav",
            7:  f"{BASE_DIR}/Lofi_90BPM/Bank 4 Breaks.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/Lofi_90BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/Lofi_90BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/Lofi_90BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/Lofi_90BPM/Bank 4 Bass.wav",
            # Column 3: Melody
            12: f"{BASE_DIR}/Lofi_90BPM/Bank 1 Melody.wav",
            13: f"{BASE_DIR}/Lofi_90BPM/Bank 2 Melody.wav",
            16: f"{BASE_DIR}/Lofi_90BPM/Bank 3 Melody.wav",
            2:  f"{BASE_DIR}/Lofi_90BPM/Bank 4 Melody.wav",
            # Column 4: FX (Pads)
            3:  f"{BASE_DIR}/Lofi_90BPM/Bank 1 Pads.wav",
            19: f"{BASE_DIR}/Lofi_90BPM/Bank 2 Pads.wav",
            14: f"{BASE_DIR}/Lofi_90BPM/Bank 3 Pads.wav",
            21: f"{BASE_DIR}/Lofi_90BPM/Bank 4 Pads.wav",
        },
    },
    "psytrance": {
        "bpm": 140.0,
        "announcement": f"{BASE_DIR}/Genre samples/Psytrance.wav",
        "sounds": {
            # Column 1: Beat (Drums)
            4:  f"{BASE_DIR}/Psytrance_140BPM/Bank 1 Drums.wav",
            5:  f"{BASE_DIR}/Psytrance_140BPM/Bank 2 Drums.wav",
            6:  f"{BASE_DIR}/Psytrance_140BPM/Bank 3 Drums.wav",
            7:  f"{BASE_DIR}/Psytrance_140BPM/Bank 4 Drums.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/Psytrance_140BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/Psytrance_140BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/Psytrance_140BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/Psytrance_140BPM/Bank 4 Bass.wav",
            # Column 3: Melody
            12: f"{BASE_DIR}/Psytrance_140BPM/Bank 1 Melody.wav",
            13: f"{BASE_DIR}/Psytrance_140BPM/Bank 2 Melody.wav",
            16: f"{BASE_DIR}/Psytrance_140BPM/Bank 3 Melody.wav",
            2:  f"{BASE_DIR}/Psytrance_140BPM/Bank 4 Melody.wav",
            # Column 4: FX
            3:  f"{BASE_DIR}/Psytrance_140BPM/Bank 1 FX.wav",
            19: f"{BASE_DIR}/Psytrance_140BPM/Bank 2 FX.wav",
            14: f"{BASE_DIR}/Psytrance_140BPM/Bank 3 FX.wav",
            21: f"{BASE_DIR}/Psytrance_140BPM/Bank 4 FX.wav",
        },
    },
    "techno": {
        "bpm": 140.0,
        "announcement": f"{BASE_DIR}/Genre samples/Techno.wav",
        "sounds": {
            # Column 1: Beat (Drum)
            4:  f"{BASE_DIR}/Techno_140BPM/Bank 1 Drum.wav",
            5:  f"{BASE_DIR}/Techno_140BPM/Bank 2 Drum.wav",
            6:  f"{BASE_DIR}/Techno_140BPM/Bank 3 Drum.wav",
            7:  f"{BASE_DIR}/Techno_140BPM/Bank 4 Drum.wav",
            # Column 2: Bass
            8:  f"{BASE_DIR}/Techno_140BPM/Bank 1 Bass.wav",
            9:  f"{BASE_DIR}/Techno_140BPM/Bank 2 Bass.wav",
            10: f"{BASE_DIR}/Techno_140BPM/Bank 3 Bass.wav",
            11: f"{BASE_DIR}/Techno_140BPM/Bank 4 Bass.wav",
            # Column 3: Melody
            12: f"{BASE_DIR}/Techno_140BPM/Bank 1 Melody.wav",
            13: f"{BASE_DIR}/Techno_140BPM/Bank 2 Melody.wav",
            16: f"{BASE_DIR}/Techno_140BPM/Bank 3 Melody.wav",
            2:  f"{BASE_DIR}/Techno_140BPM/Bank 4 Melody.wav",
            # Column 4: FX
            3:  f"{BASE_DIR}/Techno_140BPM/Bank 1 FX.wav",
            19: f"{BASE_DIR}/Techno_140BPM/Bank 2 FX.wav",
            14: f"{BASE_DIR}/Techno_140BPM/Bank 3 FX.wav",
            21: f"{BASE_DIR}/Techno_140BPM/Bank 4 FX.wav",
        },
    },
    # --- SECRET MODE: Auto-scans /home/dj-table/Secret_Songs/ for up to 16 full songs (.wav/.mp3/.ogg/.flac) ---
    "secret": {
        "bpm": 120.0,
        "announcement": f"{BASE_DIR}/Genre samples/Secret menu.wav",
        "folder": f"{BASE_DIR}/Secret menu",
        "sounds": {},
    },
}

# --- 5 Physical Genre Buttons ---
# Available loaded banks: "dnb", "glitch", "house", "leftfield", "lofi", "psytrance", "techno"
BANK_BUTTONS = {
    22: "dnb",
    24: "house",
    25: "techno",
    26: "lofi",
    27: "leftfield",  # Active 5th genre (Spares ready on disk: "glitch", "psytrance")
}

# Two buttons held down simultaneously to trigger secret mode: DnB (GPIO 22) + LoFi (GPIO 26)
SECRET_TRIGGER_BUTTONS = {22, 26}
BUTTON_DEBOUNCE_SEC = 0.12
SECRET_LOCKOUT_SEC = 1.5  # Ignore genre button events for 1.0s after Secret Mode triggers so lifting fingers never exits it
last_button_press_time = {}
secret_activated_at = 0.0

REED_SWITCH_PINS = [4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16, 2, 3, 19, 14, 21]
# Row-by-row pin order (Left-to-Right across Row 1, Row 2, Row 3, Row 4) for Secret Jukebox auto-mapping
GRID_ROW_MAJOR_PINS = [
    4,  8,  12, 3,   # Row 1
    5,  9,  13, 19,  # Row 2
    6,  10, 16, 14,  # Row 3
    7,  11, 2,  21,  # Row 4
]
SUPPORTED_JUKEBOX_EXTS = (".wav", ".mp3", ".ogg", ".flac")
LIGHT_SENSOR_PIN = 23
ANNOUNCEMENT_CHANNEL_ID = 16  # Dedicated channel so announcements never collide with pad channels 0..15

# --- FIXED SWEET-SPOT GAIN (JamesDSP handles dynamic peak limiting downstream) ---
PAD_FIXED_GAIN = 0.60
SECRET_MUSIC_GAIN = 0.65
ANNOUNCEMENT_FIXED_GAIN = 0.65

# --- PRODUCTION TIMING SETTINGS ---
DARK_DELAY = 600.0          # 10 minutes continuous darkness required
LIGHT_DELAY = 600.0         # 10 minutes continuous light required
FADE_DURATION = 18000.0     # 5 hours in seconds for gradual fade transition
SECRET_IDLE_TIMEOUT = 10.0  # Seconds of inactivity after song completion before reverting secret mode

loaded_banks = {}
loaded_announcements = {}

default_bank_name = BANK_BUTTONS[22]
current_bank_name = default_bank_name
active_secret_pin = None
inactivity_timer = None
secret_expire_timer = None

global_epoch = None
lock = threading.Lock()
current_volume = 1.0
mode = "DAY"


def set_global_volume(vol):
    global current_volume
    current_volume = max(0.0, min(1.0, vol))

    # Fixed 60% per pad so existing layers never duck when new blocks are added; JamesDSP handles peak limiting
    for i in range(16):
        pygame.mixer.Channel(i).set_volume(current_volume * PAD_FIXED_GAIN)

    # Keep Secret Mode jukebox stream matched to single-pad level
    pygame.mixer.music.set_volume(current_volume * SECRET_MUSIC_GAIN)

    # Keep dedicated announcement channel (16) matched to a single pad level
    pygame.mixer.Channel(ANNOUNCEMENT_CHANNEL_ID).set_volume(current_volume * ANNOUNCEMENT_FIXED_GAIN)

    hardware_percentage = int(current_volume * 80)
    try:
        subprocess.run(
            ["amixer", "sset", "Headphone", f"{hardware_percentage}%"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception as e:
        print(f"ALSA Mixer Error: {e}")


def get_beat_interval_for_sound(bank_name, pin):
    bank_info = MUSIC_BANKS[bank_name]
    if "song_bpms" in bank_info and pin in bank_info["song_bpms"]:
        bpm = bank_info["song_bpms"][pin]
    else:
        bpm = bank_info["bpm"]
    return 60.0 / bpm


def stop_all_audio():
    global global_epoch
    with lock:
        if current_bank_name == "secret":
            return
        print("[Timer] Inactivity detected. Fading audio out...")
        for i in range(16):
            pygame.mixer.Channel(i).fadeout(2000)
        global_epoch = None


def reset_timer():
    global inactivity_timer
    if inactivity_timer:
        inactivity_timer.cancel()
    inactivity_timer = threading.Timer(60.0, stop_all_audio)
    inactivity_timer.start()


def load_bank_into_ram(bank_name, verify_only=False):
    """Loads a bank's audio files into RAM, deduplicating shared file paths to save memory."""
    bank_info = MUSIC_BANKS[bank_name]
    loaded_banks[bank_name] = {}
    path_cache = {}
    ok_count = 0
    missing_count = 0

    for i, (pin, file_path) in enumerate(bank_info["sounds"].items()):
        if not os.path.isfile(file_path):
            # Check NFC/NFD Unicode normalization variants (e.g. Pokémon)
            import unicodedata
            alt_nfc = unicodedata.normalize("NFC", file_path)
            alt_nfd = unicodedata.normalize("NFD", file_path)
            if os.path.isfile(alt_nfc):
                file_path = alt_nfc
            elif os.path.isfile(alt_nfd):
                file_path = alt_nfd
            else:
                print(f"[MISSING FILE] Bank '{bank_name}' GPIO {pin}: {file_path}")
                missing_count += 1
                continue
        if verify_only:
            ok_count += 1
            continue
        try:
            if file_path not in path_cache:
                path_cache[file_path] = pygame.mixer.Sound(file_path)
            loaded_banks[bank_name][pin] = {
                'sound': path_cache[file_path],
                'channel': pygame.mixer.Channel(i),
                'pin': pin,
                'name': os.path.basename(file_path),
            }
            ok_count += 1
        except Exception as e:
            print(f"[LOAD ERROR] Bank '{bank_name}' GPIO {pin} ({file_path}): {e}")
            missing_count += 1

    return ok_count, missing_count


def stop_secret_music():
    """Stops the Secret Mode pygame.mixer.music stream cleanly."""
    global active_secret_pin
    pygame.mixer.music.stop()
    active_secret_pin = None


def play_secret_song(pin):
    """Streams a full-length song from disk via pygame.mixer.music (zero RAM usage)."""
    global active_secret_pin, secret_expire_timer
    song_path = MUSIC_BANKS["secret"]["sounds"].get(pin)
    if not song_path or not os.path.isfile(song_path):
        print(f"[Secret Jukebox] Slot GPIO {pin} is currently empty.")
        return

    if secret_expire_timer:
        secret_expire_timer.cancel()

    try:
        pygame.mixer.music.stop()
        pygame.mixer.music.load(song_path)
        pygame.mixer.music.set_volume(current_volume * SECRET_MUSIC_GAIN)
        pygame.mixer.music.play(loops=0)
        active_secret_pin = pin
        print(f"[Secret Jukebox] Streaming '{os.path.basename(song_path)}' on GPIO {pin}")
    except Exception as e:
        print(f"[Secret Mode] Error playing {song_path}: {e}")


def initialize_audio_banks():
    global loaded_banks, loaded_announcements
    missing_count = 0
    active_banks = set(BANK_BUTTONS.values()) | {"secret"}

    for bank_name, bank_info in MUSIC_BANKS.items():
        if bank_name not in active_banks:
            print(f"[Startup Check] Bank '{bank_name}': skipped (not assigned to a physical button)")
            continue

        if bank_name == "secret":
            secret_dir = bank_info["folder"]
            os.makedirs(secret_dir, exist_ok=True)
            audio_files = sorted(
                f for f in os.listdir(secret_dir)
                if not f.startswith(".") and f.lower().endswith(SUPPORTED_JUKEBOX_EXTS)
            )[:16]
            bank_info["sounds"] = {
                GRID_ROW_MAJOR_PINS[idx]: os.path.join(secret_dir, fname)
                for idx, fname in enumerate(audio_files)
            }
            loaded_banks["secret"] = {}
            print(f"[Startup Check] Bank 'secret': {len(audio_files)}/16 jukebox track(s) found in {secret_dir}")
            for idx, fname in enumerate(audio_files):
                print(f"    Slot {idx + 1:02d} (GPIO {GRID_ROW_MAJOR_PINS[idx]}): {fname}")
        else:
            ok_count, bank_missing = load_bank_into_ram(bank_name, verify_only=False)
            missing_count += bank_missing
            print(f"[Startup Check] Bank '{bank_name}': {ok_count}/16 samples loaded")

        ann_path = bank_info.get("announcement")
        if ann_path:
            if not os.path.isfile(ann_path):
                print(f"[MISSING ANNOUNCEMENT] Bank '{bank_name}': {ann_path}")
                missing_count += 1
            else:
                try:
                    loaded_announcements[bank_name] = pygame.mixer.Sound(ann_path)
                except Exception as e:
                    print(f"[LOAD ERROR] Announcement '{bank_name}' ({ann_path}): {e}")
                    missing_count += 1

    secret_count = len(MUSIC_BANKS["secret"]["sounds"])
    if missing_count == 0:
        print(f"[Startup Check] ALL {len(BANK_BUTTONS) * 16} active loops + {secret_count} secret jukebox tracks + {len(active_banks)} announcements verified OK!")
    else:
        print(f"[Startup Check] WARNING: {missing_count} file(s) missing or failed to load (see above).")


def play_announcement(bank_name):
    if bank_name in loaded_announcements:
        announcement_channel = pygame.mixer.Channel(ANNOUNCEMENT_CHANNEL_ID)
        announcement_channel.set_volume(current_volume * ANNOUNCEMENT_FIXED_GAIN)
        announcement_channel.play(loaded_announcements[bank_name])
    else:
        print(f"[Warning] No announcement loaded for '{bank_name}'")


def revert_from_secret():
    global current_bank_name, global_epoch
    with lock:
        if current_bank_name == "secret":
            print(f"[Secret Mode] Idle timeout reached. Reverting to {default_bank_name} mode...")
            pygame.mixer.music.fadeout(2000)
            time.sleep(2.0)
            stop_secret_music()
            current_bank_name = default_bank_name
            global_epoch = None
            play_announcement(default_bank_name)


def schedule_quantized_play(sound_data, bank_name):
    global global_epoch, secret_expire_timer
    pin = sound_data['pin']
    beat_duration = get_beat_interval_for_sound(bank_name, pin)

    if secret_expire_timer:
        secret_expire_timer.cancel()

    with lock:
        if global_epoch is None:
            if IO.input(pin) != 0:
                return
            global_epoch = time.time()
            loop_count = 0 if bank_name == "secret" else -1
            sound_data['channel'].play(sound_data['sound'], loops=loop_count)
            print(f"[Play] ({bank_name}) {sound_data['name']} on GPIO {pin}")

            if bank_name == "secret":
                sound_length = sound_data['sound'].get_length()
                secret_expire_timer = threading.Timer(sound_length + SECRET_IDLE_TIMEOUT, revert_from_secret)
                secret_expire_timer.start()
            return

    now = time.time()
    elapsed = now - global_epoch
    current_beat = elapsed / beat_duration
    next_beat_index = int(current_beat) + 1
    target_time = global_epoch + (next_beat_index * beat_duration)

    sleep_time = target_time - time.time()
    if sleep_time > 0:
        time.sleep(sleep_time)

    with lock:
        if current_bank_name != bank_name:
            return
        if IO.input(pin) != 0:
            return

        loop_count = 0 if bank_name == "secret" else -1
        sound_data['channel'].play(sound_data['sound'], loops=loop_count)
        print(f"[Play] ({bank_name}) {sound_data['name']} on GPIO {pin}")

        if bank_name == "secret":
            sound_length = sound_data['sound'].get_length()
            secret_expire_timer = threading.Timer(sound_length + SECRET_IDLE_TIMEOUT, revert_from_secret)
            secret_expire_timer.start()


def genre_button_callback(pin):
    """Handles genre button presses via IO.FALLING with Secret Mode combo + release-bounce lockout."""
    global global_epoch, current_bank_name, secret_expire_timer, secret_activated_at
    now = time.time()

    with lock:
        # Ignore any stray/release-bounce edges right after Secret Mode was engaged
        if current_bank_name == "secret" and (now - secret_activated_at) < SECRET_LOCKOUT_SEC:
            return

        if now - last_button_press_time.get(pin, 0.0) < BUTTON_DEBOUNCE_SEC:
            return
        last_button_press_time[pin] = now
        reset_timer()

        print(f"[Button] GPIO {pin} pressed -> mapped to '{BANK_BUTTONS[pin]}'")
        # Check live GPIO states for simultaneous Secret Mode combo: DnB (GPIO 22) + LoFi (GPIO 26)
        combo_held = all(IO.input(p) == 0 for p in SECRET_TRIGGER_BUTTONS)
        if pin in SECRET_TRIGGER_BUTTONS and combo_held and "secret" in loaded_banks:
            if current_bank_name != "secret":
                if secret_expire_timer:
                    secret_expire_timer.cancel()
                for channel_data in loaded_banks[current_bank_name].values():
                    channel_data['channel'].stop()
                stop_secret_music()
                play_announcement("secret")
                current_bank_name = "secret"
                global_epoch = None
                print("\n>>> SECRET MODE ACTIVATED (DnB + LoFi) - 16-Song Jukebox Ready <<<")
            else:
                print("Re-announcing SECRET MODE")
                play_announcement("secret")
            done_at = time.time()
            secret_activated_at = done_at
            for p in SECRET_TRIGGER_BUTTONS:
                last_button_press_time[p] = done_at
            return

        target_bank = BANK_BUTTONS[pin]
        if target_bank != current_bank_name:
            if secret_expire_timer:
                secret_expire_timer.cancel()
            if current_bank_name == "secret":
                stop_secret_music()
            else:
                for channel_data in loaded_banks[current_bank_name].values():
                    channel_data['channel'].stop()

            current_bank_name = target_bank
            global_epoch = None
            print(f"Switched to bank: {target_bank.upper()} (BPM: {MUSIC_BANKS[target_bank]['bpm']})")
        else:
            print(f"Re-announcing current bank: {target_bank.upper()}")
        play_announcement(target_bank)


def reed_switch_callback(pin):
    """Handles reed switch placement (LOW) and removal (HIGH) across standard & Secret Jukebox modes."""
    global secret_expire_timer
    reset_timer()
    with lock:
        if current_bank_name == "secret":
            if IO.input(pin) == 0:
                play_secret_song(pin)
            elif pin == active_secret_pin:
                stop_secret_music()
                secret_expire_timer = threading.Timer(SECRET_IDLE_TIMEOUT, revert_from_secret)
                secret_expire_timer.start()
            return

        if pin in loaded_banks[current_bank_name]:
            sound_data = loaded_banks[current_bank_name][pin]
            if IO.input(pin) == 0:
                if not sound_data['channel'].get_busy():
                    threading.Thread(target=schedule_quantized_play, args=(sound_data, current_bank_name), daemon=True).start()
            else:
                sound_data['channel'].stop()


def enforce_reed_switch_states():
    global secret_expire_timer
    while True:
        with lock:
            if current_bank_name == "secret":
                if active_secret_pin is not None and IO.input(active_secret_pin) == 1:
                    stop_secret_music()
                    secret_expire_timer = threading.Timer(SECRET_IDLE_TIMEOUT, revert_from_secret)
                    secret_expire_timer.start()
                elif active_secret_pin is not None and not pygame.mixer.music.get_busy():
                    # Song finished playing naturally while block stayed down -> start 10s revert timer
                    active_pin_done = active_secret_pin
                    stop_secret_music()
                    print(f"[Secret Jukebox] Track on GPIO {active_pin_done} finished.")
                    secret_expire_timer = threading.Timer(SECRET_IDLE_TIMEOUT, revert_from_secret)
                    secret_expire_timer.start()
            else:
                for pin, sound_data in loaded_banks[current_bank_name].items():
                    if IO.input(pin) == 1 and sound_data['channel'].get_busy():
                        sound_data['channel'].stop()
        time.sleep(0.05)


# ==============================================================================
# LIGHT SENSOR / DAY-NIGHT FADE CHECKER (COMMENTED OUT FOR BENCH TESTING)
# Uncomment this function + the startup block below once LDR sensor is wired.
# ==============================================================================
# def monitor_light_sensor():
#     global current_volume, mode
#     dark_timer = 0.0
#     light_timer = 0.0
#     last_time = time.time()
#     last_printed_state = None
#     log_counter = 0
#
#     while True:
#         now = time.time()
#         dt = now - last_time
#         last_time = now
#
#         sensor_val = IO.input(LIGHT_SENSOR_PIN)
#         if sensor_val != last_printed_state:
#             state_str = "DARK (Value: 1)" if sensor_val == 1 else "LIGHT (Value: 0)"
#             print(f"\n[Hardware Alert] GPIO {LIGHT_SENSOR_PIN} -> {state_str}")
#             last_printed_state = sensor_val
#
#         is_dark = (sensor_val == 1)
#
#         if is_dark:
#             light_timer = 0.0
#             if mode == "DAY":
#                 dark_timer += dt
#                 log_counter += 1
#                 if log_counter % 60 == 0:
#                     print(f"[Automation] Darkness detected... {int(dark_timer // 60)}/10 min required")
#                 if dark_timer >= DARK_DELAY:
#                     print("\n>>> 10 mins continuous darkness verified! Starting 5-hour fade-out... <<<")
#                     mode = "DARK"
#                     dark_timer = 0.0
#                     log_counter = 0
#             elif mode == "DARK":
#                 if current_volume > 0.0:
#                     set_global_volume(current_volume - (dt / FADE_DURATION))
#                 else:
#                     set_global_volume(0.0)
#         else:
#             dark_timer = 0.0
#             if mode == "DARK":
#                 light_timer += dt
#                 log_counter += 1
#                 if log_counter % 60 == 0:
#                     print(f"[Automation] Light detected... {int(light_timer // 60)}/10 min required")
#                 if light_timer >= LIGHT_DELAY:
#                     print("\n>>> 10 mins continuous light verified! Starting 5-hour fade-in... <<<")
#                     mode = "DAY"
#                     light_timer = 0.0
#                     log_counter = 0
#             elif mode == "DAY":
#                 if current_volume < 1.0:
#                     set_global_volume(current_volume + (dt / FADE_DURATION))
#                 else:
#                     set_global_volume(1.0)
#
#         time.sleep(1.0)


# --- Initialization Execution ---
initialize_audio_banks()

for pin in REED_SWITCH_PINS:
    if pin == LIGHT_SENSOR_PIN:
        continue
    IO.setup(pin, IO.IN, pull_up_down=IO.PUD_UP)
    IO.add_event_detect(pin, IO.BOTH, callback=reed_switch_callback, bouncetime=30)

for pin in BANK_BUTTONS.keys():
    IO.setup(pin, IO.IN, pull_up_down=IO.PUD_UP)
    IO.add_event_detect(pin, IO.FALLING, callback=genre_button_callback, bouncetime=15)

# --- LIGHT SENSOR STARTUP CHECK (COMMENTED OUT FOR BENCH TESTING) ---
# IO.setup(LIGHT_SENSOR_PIN, IO.IN, pull_up_down=IO.PUD_OFF)
# boot_light_state = IO.input(LIGHT_SENSOR_PIN)
# if boot_light_state == 1:
#     current_volume = 0.0
#     mode = "DARK"
#     print("\n[Boot State] Darkness detected on startup. Initializing at 0% VOLUME (Silent Mode).")
# else:
#     current_volume = 1.0
#     mode = "DAY"
#     print("\n[Boot State] Daylight detected on startup. Initializing at 100% VOLUME.")

# Forced 100% DAY mode while light sensor is unplugged:
current_volume = 1.0
mode = "DAY"
print("\n[Boot State] Light sensor disabled for testing. Forced 100% VOLUME (DAY Mode).")

set_global_volume(current_volume)

# --- PLAY STARTUP READY SOUND ---
ready_path = f"{BASE_DIR}/Im ready.wav"
try:
    ready_sound = pygame.mixer.Sound(ready_path)
    ready_channel = pygame.mixer.Channel(ANNOUNCEMENT_CHANNEL_ID)
    ready_channel.set_volume(ANNOUNCEMENT_FIXED_GAIN)
    ready_channel.play(ready_sound)
except Exception as e:
    print(f"Warning: Could not play '{ready_path}': {e}")

# light_thread = threading.Thread(target=monitor_light_sensor, daemon=True)
# light_thread.start()

sync_thread = threading.Thread(target=enforce_reed_switch_states, daemon=True)
sync_thread.start()

reset_timer()
print(f"\n[READY] Multibank sampler v25 running! Active default bank: '{current_bank_name}'")

try:
    pause()
except KeyboardInterrupt:
    if inactivity_timer:
        inactivity_timer.cancel()
    if secret_expire_timer:
        secret_expire_timer.cancel()
    IO.cleanup()
