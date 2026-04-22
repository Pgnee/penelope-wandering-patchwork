#!/usr/bin/env python3
"""
Generate all game audio for Penelope & the Wandering Patchwork.
Uses numpy + scipy to synthesize SFX and music programmatically.
Outputs .ogg files to the godot/audio/ directories.

Run: python3 tools/generate_audio.py
"""

import numpy as np
import struct
import wave
import os
import subprocess
import math
import tempfile

SAMPLE_RATE = 44100
BASE_PATH = "/home/p/PenelopeGame/godot/audio"
SFX_PATH = os.path.join(BASE_PATH, "sfx")
MUSIC_PATH = os.path.join(BASE_PATH, "music")

os.makedirs(SFX_PATH, exist_ok=True)
os.makedirs(MUSIC_PATH, exist_ok=True)


def save_wav(filename: str, samples: np.ndarray, sr: int = SAMPLE_RATE):
    samples = np.clip(samples, -1.0, 1.0)
    pcm = (samples * 32767).astype(np.int16)
    with wave.open(filename, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def wav_to_ogg(wav_path: str, ogg_path: str):
    # Use full path to ffmpeg (linuxbrew)
    ffmpeg = "/home/linuxbrew/.linuxbrew/bin/ffmpeg"
    result = subprocess.run(
        [ffmpeg, "-y", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "6", ogg_path],
        capture_output=True
    )
    if result.returncode != 0:
        # Fall back to sox
        result2 = subprocess.run(
            ["sox", wav_path, ogg_path],
            capture_output=True
        )
        if result2.returncode != 0:
            import shutil
            shutil.copy(wav_path, ogg_path.replace(".ogg", ".wav"))
            print(f"  (saved as .wav instead)")


def tone(freq: float, duration: float, sr: int = SAMPLE_RATE, shape: str = "sine") -> np.ndarray:
    n = int(sr * duration)
    t = np.arange(n) / sr  # Use arange instead of linspace for consistent lengths
    if shape == "sine":
        return np.sin(2 * np.pi * freq * t)
    elif shape == "square":
        return np.sign(np.sin(2 * np.pi * freq * t)) * 0.5
    elif shape == "sawtooth":
        return 2 * (t * freq - np.floor(t * freq + 0.5))
    elif shape == "triangle":
        return 2 * np.abs(2 * (t * freq - np.floor(t * freq + 0.5))) - 1
    return np.zeros(n)


def mix(*signals: np.ndarray) -> np.ndarray:
    """Mix signals of potentially different lengths by padding shorter ones."""
    if not signals:
        return np.zeros(0)
    max_len = max(len(s) for s in signals)
    out = np.zeros(max_len)
    for s in signals:
        out[:len(s)] += s
    return out


def envelope(samples: np.ndarray, attack: float, decay: float, sustain: float,
             release: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    n = len(samples)
    env = np.ones(n)
    a = int(attack * sr)
    d = int(decay * sr)
    r = int(release * sr)
    s_start = a + d
    s_end = n - r
    if a > 0:
        env[:a] = np.linspace(0, 1, a)
    if d > 0 and a + d < n:
        env[a:a+d] = np.linspace(1, sustain, d)
    if s_end > s_start:
        env[s_start:s_end] = sustain
    if r > 0 and s_end < n:
        env[s_end:s_end+r] = np.linspace(sustain, 0, min(r, n-s_end))
    return samples * env


def noise(duration: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    return np.random.randn(int(sr * duration)) * 0.3


def lowpass(samples: np.ndarray, cutoff: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    from scipy.signal import butter, filtfilt
    nyq = sr / 2.0
    b, a = butter(2, min(cutoff / nyq, 0.99), btype='low')
    return filtfilt(b, a, samples)


def reverb_simple(samples: np.ndarray, decay: float = 0.4, delay_ms: float = 80, sr: int = SAMPLE_RATE) -> np.ndarray:
    delay_samples = int(delay_ms * sr / 1000)
    out = samples.copy().astype(np.float64)
    for i in range(delay_samples, len(out)):
        out[i] += out[i - delay_samples] * decay
    return out


# ── SFX GENERATION ─────────────────────────────────────────────────────────────

def gen_ui_click():
    dur = 0.08
    s = mix(tone(800, dur) * 0.6, tone(1200, dur) * 0.3)
    s = envelope(s, 0.005, 0.04, 0.0, 0.04)
    return s

def gen_ui_success():
    # Rising two-tone chime
    s1 = envelope(tone(523, 0.12), 0.01, 0.08, 0.3, 0.05) * 0.7
    s2 = envelope(tone(659, 0.18), 0.01, 0.10, 0.3, 0.07) * 0.7
    gap = int(0.08 * SAMPLE_RATE)
    out = np.zeros(len(s1) + gap + len(s2))
    out[:len(s1)] += s1
    out[gap:gap+len(s2)] += s2
    return out * 0.8

def gen_ui_denied():
    s = mix(tone(250, 0.15, shape="square") * 0.5, tone(200, 0.15, shape="square") * 0.3)
    s = envelope(s, 0.01, 0.12, 0.0, 0.02)
    return lowpass(s, 600)

def gen_pet_penelope():
    # Soft fabric pat + warm tone
    pat = lowpass(noise(0.1), 800) * 0.5
    chime = envelope(tone(440, 0.25), 0.01, 0.15, 0.2, 0.1) * 0.6
    heart = envelope(tone(523, 0.15), 0.005, 0.10, 0.0, 0.04) * 0.4
    out = np.zeros(max(len(pat), len(chime), len(heart)))
    out[:len(pat)] += pat
    out[:len(chime)] += chime
    out[int(0.05*SAMPLE_RATE):int(0.05*SAMPLE_RATE)+len(heart)] += heart
    return out * 0.85

def gen_chore_done():
    # Soft satisfying pop + sparkle
    pop = envelope(tone(330, 0.1, shape="triangle") * 0.7, 0.005, 0.08, 0.0, 0.01)
    sparkle = envelope(tone(1047, 0.2), 0.002, 0.12, 0.1, 0.06) * 0.4
    out = np.zeros(max(len(pop), len(sparkle)))
    out[:len(pop)] += pop
    out[:len(sparkle)] += sparkle
    return out

def gen_expedition_depart():
    # Adventurous 3-note toy-box motif
    notes = [523, 659, 784]
    chunks = []
    for i, freq in enumerate(notes):
        dur = 0.18
        s = envelope(tone(freq, dur), 0.01, 0.08, 0.4, 0.08) * 0.7
        chunks.append(s)
        if i < len(notes) - 1:
            chunks.append(np.zeros(int(0.06 * SAMPLE_RATE)))
    out = np.concatenate(chunks)
    return reverb_simple(out, 0.3)

def gen_expedition_return():
    notes = [523, 659, 784, 1047]
    chunks = []
    for i, freq in enumerate(notes):
        dur = 0.22
        vol = 0.5 + i * 0.08
        s = mix(
            envelope(tone(freq, dur), 0.01, 0.08, 0.5, 0.10) * vol,
            envelope(tone(int(freq * 1.5), dur), 0.01, 0.10, 0.2, 0.06) * vol * 0.3
        )
        chunks.append(s)
        chunks.append(np.zeros(int(0.04 * SAMPLE_RATE)))
    out = np.concatenate(chunks)
    return reverb_simple(out, 0.4) * 0.8

def gen_patch_success():
    s = mix(
        envelope(tone(880, 0.12), 0.005, 0.08, 0.2, 0.04) * 0.7,
        envelope(tone(1100, 0.10), 0.005, 0.06, 0.0, 0.04) * 0.4
    )
    return s

def gen_patch_wrong():
    s = tone(200, 0.1, shape="square") * 0.4
    return envelope(s, 0.005, 0.08, 0.0, 0.01)

def gen_match_success():
    s1 = envelope(tone(659, 0.15), 0.01, 0.10, 0.3, 0.05) * 0.7
    s2 = envelope(tone(784, 0.18), 0.01, 0.10, 0.3, 0.07) * 0.7
    gap = int(0.07 * SAMPLE_RATE)
    out = np.zeros(len(s1) + gap + len(s2))
    out[:len(s1)] += s1
    out[gap:gap+len(s2)] += s2
    return out

def gen_match_fail():
    return gen_ui_denied() * 0.7

def gen_weave_hit():
    s = envelope(tone(660, 0.08, shape="triangle"), 0.002, 0.05, 0.0, 0.02) * 0.8
    return s

def gen_weave_miss():
    return envelope(tone(220, 0.06, shape="square"), 0.002, 0.04, 0.0, 0.01) * 0.4

def gen_harvest():
    pop = envelope(tone(440, 0.08), 0.003, 0.06, 0.1, 0.02) * 0.6
    rustle = lowpass(noise(0.1), 1200) * 0.25
    out = np.zeros(max(len(pop), len(rustle)))
    out[:len(pop)] += pop
    out[:len(rustle)] += rustle
    return out

def gen_star_collect():
    return mix(
        envelope(tone(1047, 0.12), 0.003, 0.08, 0.2, 0.04) * 0.7,
        envelope(tone(1319, 0.10), 0.003, 0.06, 0.1, 0.03) * 0.4
    )

def gen_obstacle_hit():
    n = lowpass(noise(0.2), 600) * 0.7
    return envelope(n, 0.001, 0.1, 0.2, 0.09)

def gen_craft_complete():
    notes = [523, 659, 784]
    chunks = [envelope(tone(f, 0.15), 0.01, 0.08, 0.4, 0.06) * 0.7 for f in notes]
    return np.concatenate(chunks + [np.zeros(int(0.05*SAMPLE_RATE))])

def gen_cooking_complete():
    s = mix(
        envelope(tone(392, 0.3), 0.02, 0.15, 0.4, 0.12) * 0.6,
        envelope(tone(494, 0.25), 0.02, 0.12, 0.3, 0.10) * 0.4
    )
    return reverb_simple(s * 0.8, 0.25)

def gen_new_stuffie():
    notes = [392, 494, 587, 784]
    chunks = []
    for freq in notes:
        s = mix(
            envelope(tone(freq, 0.2), 0.01, 0.10, 0.4, 0.08) * 0.65,
            envelope(tone(freq * 2, 0.15), 0.005, 0.08, 0.2, 0.05) * 0.25
        )
        chunks.append(s)
        chunks.append(np.zeros(int(0.05 * SAMPLE_RATE)))
    return reverb_simple(np.concatenate(chunks) * 0.85, 0.4)

def gen_door_open():
    creak_freq = np.linspace(300, 180, int(0.4 * SAMPLE_RATE))
    t = np.arange(len(creak_freq)) / SAMPLE_RATE
    creak = np.sin(2 * np.pi * creak_freq * t / SAMPLE_RATE * len(creak_freq))
    creak = lowpass(creak, 800) * 0.3
    return envelope(creak, 0.02, 0.25, 0.2, 0.1)


# ── MUSIC GENERATION ─────────────────────────────────────────────────────────

def gen_music_home_day(duration: float = 30.0):
    """Soft acoustic guitar / piano home theme — warm major key."""
    sr = SAMPLE_RATE
    # Key of C major, pentatonic
    melody_notes = [523, 587, 659, 784, 880, 784, 659, 587, 523, 494, 523, 587, 659, 740, 784]
    melody_dur = 0.6
    bass_notes  = [131, 165, 196, 131, 165, 196, 131, 196]
    bass_dur    = 1.2

    out = np.zeros(int(sr * duration))

    # Melody
    t_mel = 0.0
    mi = 0
    while t_mel < duration:
        freq = melody_notes[mi % len(melody_notes)]
        dur = melody_dur
        samples = envelope(mix(tone(freq, dur, sr) * 0.5, tone(freq*2, dur*0.8, sr) * 0.12), 0.02, 0.15, 0.4, 0.2)
        start = int(t_mel * sr)
        end = start + len(samples)
        if end > len(out): end = len(out)
        out[start:end] += samples[:end-start]
        t_mel += melody_dur * 0.9
        mi += 1

    # Bass
    t_bass = 0.0
    bi = 0
    while t_bass < duration:
        freq = bass_notes[bi % len(bass_notes)]
        dur = bass_dur
        samples = envelope(tone(freq, dur, sr, "triangle") * 0.3 + tone(freq*2, dur, sr) * 0.1, 0.05, 0.3, 0.5, 0.4)
        start = int(t_bass * sr)
        end = start + len(samples)
        if end > len(out): end = len(out)
        out[start:end] += samples[:end-start]
        t_bass += bass_dur
        bi += 1

    # Soft chord pads
    chord = [261, 330, 392]
    pad_dur = 4.0
    t_pad = 0.0
    while t_pad < duration:
        for freq in chord:
            samples = envelope(tone(freq, pad_dur, sr) * 0.08, 0.5, 0.5, 0.6, 1.0)
            start = int(t_pad * sr)
            end = start + len(samples)
            if end > len(out): end = len(out)
            out[start:end] += samples[:end-start]
        t_pad += pad_dur * 0.8

    return np.clip(out * 0.75, -1.0, 1.0)


def gen_music_home_evening(duration: float = 30.0):
    """Same melody, muted and slower. Minor feel."""
    sr = SAMPLE_RATE
    melody_notes = [392, 440, 349, 392, 330, 349, 294, 330, 392, 440]
    out = np.zeros(int(sr * duration))
    t_mel = 0.0
    mi = 0
    dur = 0.9
    while t_mel < duration:
        freq = melody_notes[mi % len(melody_notes)]
        s = envelope(tone(freq, dur, sr) * 0.35, 0.04, 0.3, 0.3, 0.4)
        start = int(t_mel * sr)
        end = start + len(s)
        if end > len(out): end = len(out)
        out[start:end] += s[:end-start]
        t_mel += dur * 0.85
        mi += 1
    # Cello-like low tones
    cello_notes = [98, 110, 131, 110]
    t_c = 0.0
    ci = 0
    while t_c < duration:
        freq = cello_notes[ci % len(cello_notes)]
        s = envelope(tone(freq, 2.4, sr, "sawtooth") * 0.15, 0.1, 0.4, 0.4, 0.6)
        s = lowpass(s, 800)
        start = int(t_c * sr)
        end = start + len(s)
        if end > len(out): end = len(out)
        out[start:end] += s[:end-start]
        t_c += 2.4 * 0.9
        ci += 1
    return np.clip(out * 0.70, -1.0, 1.0)


def gen_music_world_map(duration: float = 30.0):
    """Majestic, slightly adventurous. Toy-orchestra feel."""
    sr = SAMPLE_RATE
    theme = [523, 659, 784, 880, 784, 659, 523, 494, 523, 659, 784, 1047, 880, 784, 659]
    out = np.zeros(int(sr * duration))
    t = 0.0
    i = 0
    dur = 0.4
    while t < duration:
        freq = theme[i % len(theme)]
        s = envelope(mix(tone(freq, dur, sr) * 0.55, tone(freq*3, dur*0.6, sr) * 0.10), 0.01, 0.1, 0.5, 0.12)
        start = int(t * sr)
        end = start + len(s)
        if end > len(out): end = len(out)
        out[start:end] += s[:end-start]
        t += dur * 0.9
        i += 1
    return reverb_simple(np.clip(out * 0.8, -1.0, 1.0), 0.35, 60)


def gen_music_garden_ambient(duration: float = 30.0):
    """Very gentle, wind chimes and soft piano."""
    sr = SAMPLE_RATE
    chime_freqs = [783, 987, 1175, 1319, 1568]
    out = np.zeros(int(sr * duration))
    t = 0.0
    while t < duration:
        freq = chime_freqs[int(np.random.randint(len(chime_freqs)))]
        dur = 0.4 + np.random.rand() * 0.4
        vol = 0.2 + np.random.rand() * 0.25
        s = envelope(tone(freq, dur, sr) * vol, 0.01, 0.15, 0.2, 0.2)
        start = int(t * sr)
        end = start + len(s)
        if end > len(out): end = len(out)
        out[start:end] += s[:end-start]
        t += 0.3 + np.random.rand() * 0.8
    return reverb_simple(np.clip(out * 0.9, -1.0, 1.0), 0.5, 100)


def gen_music_minigame_rally(duration: float = 30.0):
    """Fast, bouncy, energetic runner music."""
    sr = SAMPLE_RATE
    notes = [659, 784, 880, 784, 659, 587, 523, 587, 659, 784, 880, 1047, 880, 784]
    out = np.zeros(int(sr * duration))
    t = 0.0
    i = 0
    dur = 0.25
    while t < duration:
        freq = notes[i % len(notes)]
        s = envelope(tone(freq, dur, sr, "square") * 0.35 + tone(freq, dur, sr) * 0.3, 0.005, 0.05, 0.4, 0.05)
        start = int(t * sr)
        end = start + len(s)
        if end > len(out): end = len(out)
        out[start:end] += s[:end-start]
        t += dur
        i += 1
    # Bass drum kick every 0.5s
    kick_period = int(0.5 * sr)
    for ki in range(0, len(out), kick_period):
        kick_len = int(0.12 * sr)
        kick_freq = np.linspace(180, 40, kick_len)
        t_k = np.arange(kick_len) / sr
        kick = np.sin(2 * np.pi * np.cumsum(kick_freq) / sr)
        kick = envelope(kick, 0.001, 0.06, 0.0, 0.05) * 0.5
        end_k = ki + kick_len
        if end_k > len(out): end_k = len(out)
        out[ki:end_k] += kick[:end_k-ki]
    return np.clip(out * 0.8, -1.0, 1.0)


def gen_music_tower_ambient(duration: float = 30.0):
    """Mysterious, slightly magical. High register sustained notes."""
    sr = SAMPLE_RATE
    notes = [1047, 1175, 988, 880, 1047, 1319, 1175, 1047]
    out = np.zeros(int(sr * duration))
    t = 0.0
    i = 0
    while t < duration:
        freq = notes[i % len(notes)]
        dur = 2.5 + np.random.rand()
        s = envelope(mix(tone(freq, dur, sr) * 0.25, tone(freq*2, dur*0.7, sr) * 0.06), 0.5, 0.3, 0.5, 0.8)
        start = int(t * sr)
        end = start + len(s)
        if end > len(out): end = len(out)
        out[start:end] += s[:end-start]
        t += 1.8 + np.random.rand() * 0.8
        i += 1
    return reverb_simple(np.clip(out * 0.85, -1.0, 1.0), 0.55, 120)


# ── MAIN ──────────────────────────────────────────────────────────────────────

def generate_all():
    print("Generating all SFX and music for Penelope & the Wandering Patchwork...")

    sfx_map = {
        "ui_click":          gen_ui_click,
        "ui_success":        gen_ui_success,
        "ui_denied":         gen_ui_denied,
        "pet_penelope":      gen_pet_penelope,
        "chore_done":        gen_chore_done,
        "expedition_depart": gen_expedition_depart,
        "expedition_return": gen_expedition_return,
        "patch_success":     gen_patch_success,
        "patch_wrong":       gen_patch_wrong,
        "match_success":     gen_match_success,
        "match_fail":        gen_match_fail,
        "weave_hit":         gen_weave_hit,
        "weave_miss":        gen_weave_miss,
        "harvest":           gen_harvest,
        "star_collect":      gen_star_collect,
        "obstacle_hit":      gen_obstacle_hit,
        "craft_complete":    gen_craft_complete,
        "cooking_complete":  gen_cooking_complete,
        "new_stuffie":       gen_new_stuffie,
        "door_open":         gen_door_open,
    }

    music_map = {
        "home_day":       (gen_music_home_day,     60.0),
        "home_evening":   (gen_music_home_evening, 60.0),
        "world_map":      (gen_music_world_map,    60.0),
        "garden_ambient": (gen_music_garden_ambient, 60.0),
        "minigame_rally": (gen_music_minigame_rally, 60.0),
        "tower_ambient":  (gen_music_tower_ambient, 60.0),
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        # SFX
        for name, gen_fn in sfx_map.items():
            print(f"  Generating SFX: {name}...", end=" ")
            try:
                samples = gen_fn()
                wav_path = os.path.join(tmpdir, f"{name}.wav")
                ogg_path = os.path.join(SFX_PATH, f"{name}.ogg")
                save_wav(wav_path, samples)
                wav_to_ogg(wav_path, ogg_path)
                print("OK")
            except Exception as e:
                print(f"ERROR: {e}")

        # Music
        for name, (gen_fn, dur) in music_map.items():
            print(f"  Generating music: {name} ({dur}s)...", end=" ")
            try:
                samples = gen_fn(dur)
                wav_path = os.path.join(tmpdir, f"{name}.wav")
                ogg_path = os.path.join(MUSIC_PATH, f"{name}.ogg")
                save_wav(wav_path, samples)
                wav_to_ogg(wav_path, ogg_path)
                print("OK")
            except Exception as e:
                print(f"ERROR: {e}")

    print("\nAudio generation complete!")
    print(f"SFX:   {SFX_PATH}")
    print(f"Music: {MUSIC_PATH}")

    # Verify
    sfx_files = [f for f in os.listdir(SFX_PATH) if f.endswith(('.ogg','.wav'))]
    music_files = [f for f in os.listdir(MUSIC_PATH) if f.endswith(('.ogg','.wav'))]
    print(f"\n{len(sfx_files)} SFX files, {len(music_files)} music files generated.")


if __name__ == "__main__":
    generate_all()
