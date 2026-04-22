"""
Cozy game sound synthesizer for PenelopeGame.
Generates all SFX and regenerates music with proper cozy character.
Uses numpy + scipy for synthesis, ffmpeg for OGG encoding.
Run: python3 tools/generate_cozy_sounds.py
"""
import numpy as np
import scipy.signal as sig
import subprocess, os, tempfile, struct, wave

SR = 44100
SFX_DIR  = "/home/p/PenelopeGame/godot/audio/sfx"
MUSIC_DIR = "/home/p/PenelopeGame/godot/audio/music"
os.makedirs(SFX_DIR, exist_ok=True)
os.makedirs(MUSIC_DIR, exist_ok=True)


# ── Core synthesis helpers ────────────────────────────────────────────────────

def t(dur): return np.linspace(0, dur, int(SR * dur), endpoint=False)

def sine(freq, dur, phase=0.0):
    return np.sin(2 * np.pi * freq * t(dur) + phase)

def sawtooth(freq, dur):
    return sig.sawtooth(2 * np.pi * freq * t(dur))

def triangle(freq, dur):
    return sig.sawtooth(2 * np.pi * freq * t(dur), width=0.5)

def noise(dur, color='white'):
    n = np.random.randn(int(SR * dur))
    if color == 'pink':
        # Pink noise: 1/f filtering
        b, a = sig.butter(1, 0.02, btype='low')
        n = sig.lfilter(b, a, n) * 6 + n * 0.3
    return n

def env_adsr(n_samples, attack, decay, sustain_level, release, total):
    """ADSR envelope — times in seconds, sustain_level 0-1."""
    env = np.ones(n_samples)
    a_s = int(attack * SR)
    d_s = int(decay * SR)
    r_s = int(release * SR)
    sus_s = n_samples - a_s - d_s - r_s

    if a_s > 0:
        env[:a_s] = np.linspace(0, 1, a_s)
    if d_s > 0 and a_s + d_s <= n_samples:
        env[a_s:a_s+d_s] = np.linspace(1, sustain_level, d_s)
    if sus_s > 0:
        env[a_s+d_s:a_s+d_s+max(0,sus_s)] = sustain_level
    if r_s > 0:
        r_s = min(r_s, n_samples)
        env[-r_s:] = np.linspace(sustain_level, 0, r_s)
    return env

def apply_env(signal, attack, decay, sustain, release):
    n = len(signal)
    env = env_adsr(n, attack, decay, sustain, release, n / SR)
    return signal * env

def reverb_simple(signal, room=0.35, damp=0.55, wet=0.35):
    """Simple Schroeder reverb."""
    delays_ms = [29.7, 37.1, 41.1, 43.7, 5.0, 1.7]
    delays_s  = [d / 1000 for d in delays_ms]
    out = signal.copy()
    for d in delays_s[:4]:  # comb filters
        n_d = int(d * SR)
        buf = np.zeros(len(signal) + n_d)
        buf[:len(signal)] += signal
        for i in range(len(signal)):
            buf[i + n_d] += buf[i] * damp
        out += buf[:len(signal)] * 0.3
    return signal * (1 - wet) + out[:len(signal)] * wet

def lowpass(signal, cutoff_hz, order=4):
    nyq = SR / 2
    b, a = sig.butter(order, min(cutoff_hz / nyq, 0.99), btype='low')
    return sig.lfilter(b, a, signal)

def highpass(signal, cutoff_hz, order=2):
    nyq = SR / 2
    b, a = sig.butter(order, min(cutoff_hz / nyq, 0.99), btype='high')
    return sig.lfilter(b, a, signal)

def mix(*signals, levels=None):
    """Mix multiple signals to the longest length."""
    max_len = max(len(s) for s in signals)
    out = np.zeros(max_len)
    for i, s in enumerate(signals):
        lvl = levels[i] if levels else 1.0 / len(signals)
        out[:len(s)] += s * lvl
    return out

def normalize(signal, peak=0.85):
    m = np.max(np.abs(signal))
    return signal * (peak / m) if m > 0 else signal

def fade_out(signal, dur=0.05):
    n = int(dur * SR)
    if n > 0 and n < len(signal):
        signal[-n:] *= np.linspace(1, 0, n)
    return signal

def karplus_strong(freq, dur, decay=0.995):
    """Plucked string via Karplus-Strong."""
    n_buf = int(SR / freq)
    buf = np.random.randn(n_buf)
    out = np.zeros(int(SR * dur))
    for i in range(len(out)):
        out[i] = buf[i % n_buf]
        buf[i % n_buf] = (buf[i % n_buf] + buf[(i+1) % n_buf]) * 0.5 * decay
    return out

def bell_tone(freq, dur, bright=0.3):
    """Harmonic bell tone with natural decay."""
    harmonics = [(1, 1.0), (2.756, 0.55), (5.404, 0.25), (8.933, 0.12), (13.34, 0.06)]
    decays    = [2.8, 1.8, 1.0, 0.55, 0.3]
    out = np.zeros(int(SR * dur))
    ttime = t(dur)
    for (ratio, amp), dec in zip(harmonics, decays):
        partial = amp * np.sin(2 * np.pi * freq * ratio * ttime)
        partial *= np.exp(-dec * ttime)
        out += partial
    return out * bright

def chime_seq(freqs, note_dur=0.18, gap=0.06, tail=0.6):
    """Sequence of bell tones — wind-chime effect."""
    total = len(freqs) * (note_dur + gap) + tail
    out = np.zeros(int(SR * total))
    for i, f in enumerate(freqs):
        onset = int(i * (note_dur + gap) * SR)
        note = bell_tone(f, note_dur + tail)
        end = onset + len(note)
        if end <= len(out):
            out[onset:end] += note
        else:
            out[onset:] += note[:len(out)-onset]
    return out


def save_ogg(signal, path, quality=6):
    """Save numpy array as OGG via ffmpeg at given quality (0-10)."""
    signal = normalize(signal)
    signal_16 = (signal * 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
        wav_path = tmp.name
    with wave.open(wav_path, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(signal_16.tobytes())
    subprocess.run([
        'ffmpeg', '-y', '-i', wav_path,
        '-c:a', 'libvorbis', '-q:a', str(quality),
        path
    ], capture_output=True)
    os.unlink(wav_path)
    size_kb = os.path.getsize(path) / 1024
    print(f"  ✓ {os.path.basename(path)}  ({size_kb:.1f} KB, {len(signal)/SR:.2f}s)")


# ── SFX generators ────────────────────────────────────────────────────────────

def sfx_ui_click():
    """Soft wooden-key click — gentle, not jarring."""
    # Transient click body
    body = lowpass(noise(0.015, 'white'), 3000) * 0.6
    # Soft resonant tail
    res  = apply_env(sine(520, 0.18), 0.001, 0.02, 0.4, 0.14)
    res2 = apply_env(sine(920, 0.12), 0.001, 0.01, 0.3, 0.10)
    out  = mix(body, res, res2, levels=[0.6, 0.25, 0.15])
    out  = lowpass(out, 4000)
    return fade_out(out, 0.04)


def sfx_ui_success():
    """Ascending wind-chime arpeggio — C maj7 sparkle."""
    # C4-E4-G4-B4 arpeggio (261, 329, 392, 494 Hz)
    freqs = [523.25, 659.25, 783.99, 987.77]
    out = chime_seq(freqs, note_dur=0.20, gap=0.05, tail=0.9)
    # Add sparkle shimmer overtones
    sparkle = apply_env(sine(2093, len(out)/SR), 0.02, 0.05, 0.3, 0.3) * 0.15
    out = mix(out, sparkle, levels=[0.85, 0.15])
    return reverb_simple(out, room=0.3, wet=0.28)


def sfx_ui_denied():
    """Soft low rejection — muffled descending thud, not harsh buzz."""
    tone1 = apply_env(sine(220, 0.5), 0.008, 0.06, 0.55, 0.35)
    tone2 = apply_env(sine(185, 0.5), 0.008, 0.08, 0.45, 0.38)
    wobble = np.sin(2 * np.pi * 8 * t(0.5))  # slight tremolo
    out = (tone1 + tone2 * 0.7) * (0.85 + 0.15 * wobble)
    out = lowpass(out, 1200)
    return fade_out(out, 0.08)


def sfx_pet_penelope():
    """Magical sparkle — rising glitter cascade."""
    freqs = [880, 1108, 1318, 1760, 2093, 2637]
    out = np.zeros(int(SR * 1.2))
    for i, f in enumerate(freqs):
        onset = int(i * 0.07 * SR)
        note  = bell_tone(f, 0.7, bright=0.25)
        end   = onset + len(note)
        if end < len(out):
            out[onset:end] += note
    # Sparkle shimmer
    shimmer = apply_env(sine(3520, 0.8) * 0.08, 0.01, 0.1, 0.5, 0.5)
    out[:len(shimmer)] += shimmer
    return reverb_simple(out, room=0.25, wet=0.3)


def sfx_chore_done():
    """Satisfying home-complete bell — warm, resonant ding."""
    # C5 bell with rich harmonics
    bell = bell_tone(523.25, 1.4, bright=0.55)
    bell = apply_env(bell, 0.003, 0.04, 0.75, 0.9) * 0.8
    # Soft chord support
    chord1 = apply_env(sine(392, 1.0), 0.01, 0.06, 0.4, 0.7) * 0.18
    chord2 = apply_env(sine(659, 0.8), 0.01, 0.05, 0.3, 0.6) * 0.12
    out = mix(bell, chord1, chord2, levels=[0.7, 0.18, 0.12])
    return reverb_simple(out, room=0.4, wet=0.32)


def sfx_expedition_depart():
    """Adventure departure — two-note horn signal, warm brass."""
    dur = 2.0
    # Horn 1 — sustained G4 then C5
    def horn_note(freq, start, length):
        s = apply_env(sine(freq, length) * 0.6
                    + sine(freq*2, length) * 0.22
                    + sine(freq*3, length) * 0.10
                    + sine(freq*0.5, length) * 0.08,
                    0.04, 0.05, 0.88, 0.25)
        out = np.zeros(int(SR * dur))
        n = int(length * SR)
        st = int(start * SR)
        out[st:st+n] = s[:min(n, len(out)-st)]
        return out
    note1 = horn_note(392.0, 0.0, 0.75)
    note2 = horn_note(523.25, 0.7, 1.0)
    out   = note1 + note2
    out   = reverb_simple(out, room=0.55, wet=0.35)
    return fade_out(out, 0.12)


def sfx_expedition_return():
    """Triumphant return — resolved ascending fanfare."""
    dur = 2.8
    schedule = [
        (523.25, 0.0, 0.4),   # C5
        (659.25, 0.32, 0.4),  # E5
        (783.99, 0.62, 0.5),  # G5
        (1046.5, 0.90, 0.9),  # C6 — high resolution
    ]
    out = np.zeros(int(SR * dur))
    for freq, start, length in schedule:
        note = bell_tone(freq, length + 0.5, bright=0.5)
        note = apply_env(note, 0.01, 0.04, 0.85, 0.5)
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out):
            out[st:st+n] += note * 0.55
        # Harmony a third below
        harm = bell_tone(freq * 0.794, length + 0.4, bright=0.3)
        harm = apply_env(harm, 0.015, 0.04, 0.7, 0.5)
        hn = len(harm)
        if st + hn <= len(out):
            out[st:st+hn] += harm * 0.25
    out = reverb_simple(out, room=0.5, wet=0.3)
    return fade_out(out, 0.15)


def sfx_patch_success():
    """Quick satisfying snap + chime — patch clicked into place."""
    snap = apply_env(lowpass(noise(0.04, 'white'), 2500), 0.001, 0.01, 0.3, 0.025) * 0.45
    chime1 = apply_env(bell_tone(880, 0.5, bright=0.35), 0.001, 0.02, 0.7, 0.35) * 0.55
    out = np.zeros(int(SR * 0.6))
    out[:len(snap)] += snap
    delay = int(0.04 * SR)
    out[delay:delay+len(chime1)] += chime1
    return reverb_simple(out, room=0.2, wet=0.22)


def sfx_patch_wrong():
    """Short soft rejection wobble."""
    wobble_freq = 180
    wobble = apply_env(sine(wobble_freq, 0.35) * 0.7
                     + sine(wobble_freq * 1.5, 0.35) * 0.25,
                     0.005, 0.02, 0.55, 0.28)
    wobble = lowpass(wobble, 1400)
    return fade_out(wobble, 0.06)


def sfx_match_success():
    """Cheerful pair-match sparkle — two-note ping."""
    note1 = bell_tone(783.99, 0.8, bright=0.4)
    note2 = bell_tone(1046.5, 0.7, bright=0.4)
    out = np.zeros(int(SR * 1.0))
    e1 = apply_env(note1, 0.001, 0.03, 0.8, 0.5) * 0.55
    e2 = apply_env(note2, 0.001, 0.03, 0.75, 0.5) * 0.5
    out[:len(e1)] += e1
    delay = int(0.15 * SR)
    out[delay:delay+len(e2)] += e2
    return reverb_simple(out, room=0.3, wet=0.28)


def sfx_match_fail():
    """Soft sad descending tone — gentle, not punishing."""
    tone = apply_env(sine(392, 0.5) * 0.55
                   + sine(370, 0.5) * 0.3,
                   0.005, 0.04, 0.5, 0.4)
    tone = lowpass(tone, 1600)
    return fade_out(tone, 0.07)


def sfx_weave_hit():
    """Satisfying fabric thump — loom hit."""
    thump = apply_env(lowpass(noise(0.08, 'pink'), 600), 0.001, 0.025, 0.2, 0.05) * 0.7
    tick  = apply_env(sine(380, 0.12), 0.001, 0.01, 0.3, 0.09) * 0.3
    out = np.zeros(int(SR * 0.22))
    out[:len(thump)] += thump
    out[:len(tick)]  += tick
    return out


def sfx_weave_miss():
    """Soft whoosh miss."""
    whoosh = apply_env(lowpass(noise(0.12, 'white'), 1800), 0.005, 0.03, 0.25, 0.07) * 0.5
    return highpass(whoosh, 200)


def sfx_harvest():
    """Pluck and gather — string pluck with rustling."""
    pluck = karplus_strong(440, 0.5, decay=0.990) * 0.6
    rustle = apply_env(lowpass(noise(0.15, 'pink'), 800), 0.01, 0.03, 0.3, 0.1) * 0.2
    out = np.zeros(int(SR * 0.55))
    out[:len(pluck)]  += pluck[:len(out)]
    out[:len(rustle)] += rustle
    return fade_out(out, 0.05)


def sfx_star_collect():
    """Bright sparkle collect — ascending twinkle."""
    freqs = [1046.5, 1318.5, 1568.0]
    out = np.zeros(int(SR * 0.65))
    for i, f in enumerate(freqs):
        onset = int(i * 0.07 * SR)
        note  = apply_env(bell_tone(f, 0.5, bright=0.45), 0.001, 0.02, 0.8, 0.4) * 0.55
        end   = onset + len(note)
        if end <= len(out):
            out[onset:end] += note
    return reverb_simple(out, room=0.2, wet=0.2)


def sfx_obstacle_hit():
    """Soft padded thud — hit something, nothing sharp."""
    thud = apply_env(lowpass(noise(0.12, 'pink'), 500), 0.001, 0.03, 0.3, 0.08) * 0.7
    tone = apply_env(sine(160, 0.25), 0.001, 0.03, 0.3, 0.2) * 0.3
    out = np.zeros(int(SR * 0.35))
    out[:len(thud)] += thud[:len(out)]
    out[:len(tone)] += tone[:len(out)]
    return out


def sfx_craft_complete():
    """Crafting complete — warm ascending resolution chime."""
    # F-A-C-F arpeggio (craft resolution)
    freqs = [349.23, 440.0, 523.25, 698.46]
    out = chime_seq(freqs, note_dur=0.22, gap=0.07, tail=1.1)
    out = reverb_simple(out, room=0.4, wet=0.3)
    return fade_out(out, 0.1)


def sfx_cooking_complete():
    """Kitchen ding — gentle pot-lid bell."""
    bell1 = bell_tone(880, 1.5, bright=0.45)
    bell2 = bell_tone(1108, 1.2, bright=0.3)
    e1 = apply_env(bell1, 0.002, 0.03, 0.9, 0.9) * 0.6
    e2 = apply_env(bell2, 0.002, 0.02, 0.8, 0.8) * 0.35
    out = np.zeros(int(SR * 1.8))
    out[:len(e1)] += e1
    delay = int(0.06 * SR)
    out[delay:delay+len(e2)] += e2[:len(out)-delay]
    return reverb_simple(out, room=0.35, wet=0.3)


def sfx_new_stuffie():
    """Magical stuffie arrival — sparkle cascade + resolution."""
    # Rising sparkle
    freqs_up = [523.25, 659.25, 783.99, 987.77, 1174.66, 1396.91, 1760.0]
    sparkle  = chime_seq(freqs_up, note_dur=0.14, gap=0.05, tail=0.5)
    # Resolution chord
    res_freqs = [523.25, 659.25, 783.99]
    resolution = np.zeros(int(SR * 2.0))
    onset = int(0.65 * SR)
    for f in res_freqs:
        note = apply_env(bell_tone(f, 1.8, bright=0.4), 0.005, 0.05, 0.85, 1.2) * 0.35
        if onset + len(note) <= len(resolution):
            resolution[onset:onset+len(note)] += note
    total = int(SR * 2.8)
    out = np.zeros(total)
    out[:len(sparkle)] += sparkle[:total]
    out[:len(resolution)] += resolution[:total]
    out = reverb_simple(out, room=0.45, wet=0.35)
    return fade_out(out, 0.2)


def sfx_door_open():
    """Soft wooden door creak with spring click."""
    # Low creak sweep
    n = int(SR * 0.9)
    ttime = np.linspace(0, 0.9, n)
    freq_sweep = 180 + 80 * ttime  # rising creak
    creak = np.sin(2 * np.pi * np.cumsum(freq_sweep) / SR)
    creak *= apply_env(creak, 0.02, 0.1, 0.5, 0.4)
    creak  = lowpass(creak, 800) * 0.4
    # Add wood grain noise
    grain = apply_env(lowpass(noise(0.9, 'pink'), 400), 0.02, 0.1, 0.4, 0.5) * 0.2
    # Final click at end
    click_t = 0.72
    click_onset = int(click_t * SR)
    click = apply_env(lowpass(noise(0.08, 'white'), 3000), 0.001, 0.02, 0.3, 0.05) * 0.35
    out = np.zeros(n)
    out += creak + grain
    end = click_onset + len(click)
    if end <= len(out):
        out[click_onset:end] += click
    return fade_out(out, 0.1)


# ── Music generators ─────────────────────────────────────────────────────────
# Better ambient music with proper harmonic structure and loopable form.

NOTES = {
    'C3': 130.81, 'D3': 146.83, 'E3': 164.81, 'F3': 174.61,
    'G3': 196.00, 'A3': 220.00, 'B3': 246.94,
    'C4': 261.63, 'D4': 293.66, 'E4': 329.63, 'F4': 349.23,
    'G4': 392.00, 'A4': 440.00, 'B4': 493.88,
    'C5': 523.25, 'D5': 587.33, 'E5': 659.25, 'F5': 698.46,
    'G5': 783.99, 'A5': 880.00,
}

def soft_pad(freq, dur, attack=0.4, release=1.0):
    """Warm sine pad with subtle harmonics."""
    s = (sine(freq, dur) * 0.6
       + sine(freq * 2, dur) * 0.18
       + sine(freq * 3, dur) * 0.07
       + sine(freq * 0.5, dur) * 0.12)
    return apply_env(s, attack, 0.1, 0.85, release)

def piano_note(freq, dur):
    """Soft piano-like tone via KS + bell blend."""
    ks   = karplus_strong(freq, dur, decay=0.998) * 0.55
    bell = bell_tone(freq, dur, bright=0.3)
    env  = apply_env(np.ones(len(ks)), 0.005, 0.08, 0.7, 0.5)
    return (ks + bell[:len(ks)] * 0.3) * env[:len(ks)]

def music_home_day(dur=62.0):
    """Warm cozy home theme — C major, gentle piano + pad."""
    out = np.zeros(int(SR * dur))
    # Pad progression: C - G/B - Am - F  (cozy standard)
    pad_chords = [
        (['C3','E3','G3'], 0.0,  16.0),
        (['B2','D3','G3'], 16.0, 16.0),
        (['A2','C3','E3'], 32.0, 16.0),
        (['F2','A2','C3'], 48.0, 14.0),
    ]
    for notes_list, start, length in pad_chords:
        for note_name in notes_list:
            f = NOTES.get(note_name, 261.63)
            pad = soft_pad(f, length, attack=0.6, release=2.0) * 0.14
            st  = int(start * SR)
            n   = len(pad)
            if st + n <= len(out): out[st:st+n] += pad

    # Melody: simple waltz-like piano figures every 4 bars
    melody = [
        ('E4', 0.0, 0.45), ('G4', 0.5, 0.45), ('C5', 1.0, 0.9),
        ('B4', 2.0, 0.45), ('A4', 2.5, 0.9),
        ('G4', 4.0, 0.45), ('E4', 4.5, 0.45), ('F4', 5.0, 0.9),
        ('E4', 6.0, 0.45), ('D4', 6.5, 1.8),
        ('C4', 8.0, 0.45), ('E4', 8.5, 0.45), ('G4', 9.0, 0.9),
        ('A4', 10.0, 0.45), ('G4', 10.5, 0.9),
        ('F4', 12.0, 0.45), ('A4', 12.5, 0.45), ('C5', 13.0, 1.8),
        ('B4', 16.0, 0.45), ('D5', 16.5, 0.45), ('G5', 17.0, 0.9),
        ('F5', 18.0, 0.45), ('E5', 18.5, 0.9),
        ('D5', 20.0, 0.45), ('B4', 20.5, 0.45), ('C5', 21.0, 0.9),
        ('A4', 22.0, 1.8),
        ('E5', 24.0, 0.45), ('C5', 24.5, 0.45), ('G4', 25.0, 0.9),
        ('A4', 26.0, 0.45), ('C5', 26.5, 0.9),
        ('D5', 28.0, 0.45), ('E5', 28.5, 0.45), ('G5', 29.0, 1.8),
        ('E5', 32.0, 0.45), ('C5', 32.5, 0.45), ('A4', 33.0, 0.9),
        ('G4', 34.0, 0.45), ('F4', 34.5, 0.9),
        ('E4', 36.0, 0.45), ('G4', 36.5, 0.45), ('C5', 37.0, 0.9),
        ('D5', 38.0, 0.45), ('C5', 38.5, 0.45), ('B4', 39.0, 0.9),
        ('A4', 40.0, 1.8),
        ('C5', 42.0, 0.45), ('E5', 42.5, 0.45), ('G5', 43.0, 0.9),
        ('F5', 44.0, 0.45), ('D5', 44.5, 0.9),
        ('E5', 46.0, 0.45), ('C5', 46.5, 0.45), ('G4', 47.0, 1.8),
    ]
    for note_name, start, length in melody:
        if start + length > dur: continue
        f    = NOTES.get(note_name, 440)
        note = piano_note(f, length + 0.5) * 0.28
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out): out[st:st+n] += note

    # Gentle bass
    bass_notes = [
        ('C3', 0.0, 4.0), ('G3', 4.0, 4.0), ('A3', 8.0, 4.0), ('F3', 12.0, 4.0),
        ('G3', 16.0, 4.0), ('D3', 20.0, 4.0), ('E3', 24.0, 4.0), ('F3', 28.0, 4.0),
        ('C3', 32.0, 4.0), ('G3', 36.0, 4.0), ('A3', 40.0, 4.0), ('F3', 44.0, 4.0),
        ('G3', 48.0, 4.0), ('F3', 52.0, 4.0), ('C3', 56.0, 6.0),
    ]
    for note_name, start, length in bass_notes:
        if start + length > dur: continue
        f    = NOTES.get(note_name, 130)
        note = soft_pad(f, length, attack=0.3, release=0.8) * 0.18
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out): out[st:st+n] += note

    # Subtle shimmer (high quiet harmonics)
    for i in range(int(dur / 3)):
        onset = int(i * 3.0 * SR + 0.5 * SR)
        if onset >= len(out): break
        shimmer_freqs = [1046.5, 1318.5, 1568.0]
        for sf in shimmer_freqs:
            s = bell_tone(sf, 2.0, bright=0.06)
            e = apply_env(s, 0.01, 0.05, 0.5, 1.5) * 0.04
            end = onset + len(e)
            if end <= len(out): out[onset:end] += e

    return lowpass(out, 8000)


def music_home_evening(dur=62.0):
    """Softer evening theme — Am, more melancholic and dreamy."""
    out = np.zeros(int(SR * dur))
    # Am - F - C - G progression
    pad_chords = [
        (['A2','C3','E3'], 0.0,  16.0),
        (['F2','A2','C3'], 16.0, 16.0),
        (['C3','E3','G3'], 32.0, 16.0),
        (['G2','B2','D3'], 48.0, 14.0),
    ]
    for notes_list, start, length in pad_chords:
        for note_name in notes_list:
            f   = NOTES.get(note_name, 220)
            pad = soft_pad(f, length, attack=0.8, release=2.5) * 0.13
            st  = int(start * SR)
            n   = len(pad)
            if st + n <= len(out): out[st:st+n] += pad

    # Sparse, gentle melody
    melody = [
        ('A4', 0.0, 0.9), ('E4', 1.2, 0.9), ('C4', 2.4, 1.8),
        ('G4', 4.8, 0.9), ('F4', 6.0, 1.8),
        ('E4', 8.0, 0.9), ('A4', 9.2, 0.9), ('C5', 10.4, 2.0),
        ('B4', 12.8, 0.9), ('G4', 14.0, 2.0),
        ('F4', 16.0, 0.9), ('A4', 17.2, 0.9), ('C5', 18.4, 1.8),
        ('E5', 20.0, 1.2), ('D5', 21.5, 1.8),
        ('C5', 24.0, 0.9), ('A4', 25.2, 0.9), ('G4', 26.4, 2.0),
        ('F4', 28.0, 0.9), ('E4', 29.2, 2.8),
        ('A4', 32.0, 1.2), ('G4', 33.5, 0.9), ('F4', 34.8, 1.8),
        ('E4', 36.0, 0.9), ('D4', 37.2, 2.8),
        ('C4', 40.0, 1.2), ('E4', 41.5, 0.9), ('G4', 42.8, 2.0),
        ('A4', 44.0, 0.9), ('B4', 45.2, 0.9), ('C5', 46.4, 3.5),
        ('E4', 50.0, 0.9), ('A4', 51.2, 3.8),
    ]
    for note_name, start, length in melody:
        if start + length > dur: continue
        f    = NOTES.get(note_name, 440)
        note = piano_note(f, length + 0.8) * 0.22
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out): out[st:st+n] += note

    return lowpass(out, 7000)


def music_tower_ambient(dur=62.0):
    """Mysterious tower — sparse, ethereal, minor key atmosphere."""
    out = np.zeros(int(SR * dur))
    # Slow pad drone on Dm
    for f_name, lvl in [('D3',0.14),('A3',0.10),('F3',0.08)]:
        pad = soft_pad(NOTES[f_name], dur, attack=1.5, release=3.0) * lvl
        out[:len(pad)] += pad

    # Occasional ethereal bell notes
    schedule = [
        ('D5', 2.0, 0.5), ('A4', 5.5, 0.5), ('F4', 9.0, 0.5),
        ('E5', 13.0, 0.5), ('C5', 17.5, 0.5), ('D5', 22.0, 0.5),
        ('A5', 26.5, 0.5), ('G4', 31.0, 0.5), ('F5', 35.5, 0.5),
        ('E4', 40.0, 0.5), ('D5', 44.5, 0.5), ('C5', 49.0, 0.5),
        ('A4', 53.5, 0.5), ('D5', 57.0, 0.5),
    ]
    for note_name, start, length in schedule:
        if start + length > dur: continue
        f    = NOTES[note_name]
        note = apply_env(bell_tone(f, length + 2.5, bright=0.3), 0.005, 0.05, 0.7, 2.0) * 0.28
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out): out[st:st+n] += note

    # Low mysterious rumble
    rumble = lowpass(noise(dur, 'pink'), 120) * 0.05
    out[:len(rumble)] += rumble

    return lowpass(out, 6000)


def music_world_map(dur=62.0):
    """World map theme — adventurous, bright, G major."""
    out = np.zeros(int(SR * dur))
    # Brighter pad chords
    chords = [
        (['G3','B3','D4'], 0.0,  12.0),
        (['C3','E3','G3'], 12.0, 12.0),
        (['D3','F3','A3'], 24.0, 12.0),
        (['G3','B3','D4'], 36.0, 12.0),
        (['Em','G3','B3'], 48.0, 14.0),
    ]
    chord_map = {'Em':'E3'}
    for notes_list, start, length in chords:
        for note_name in notes_list:
            nn = chord_map.get(note_name, note_name)
            f  = NOTES.get(nn, 261)
            pad = soft_pad(f, length, attack=0.4, release=1.5) * 0.13
            st  = int(start * SR)
            n   = len(pad)
            if st + n <= len(out): out[st:st+n] += pad

    # Bouncy melody
    melody = [
        ('G4',0.0,0.3),('B4',0.35,0.3),('D5',0.7,0.6),
        ('E5',1.4,0.3),('D5',1.75,0.3),('B4',2.1,0.6),
        ('A4',2.8,0.3),('G4',3.15,0.3),('A4',3.5,0.6),
        ('B4',4.2,0.3),('G4',4.55,0.6),
        ('C5',5.3,0.3),('E5',5.65,0.3),('G5',6.0,0.9),
        ('F5',7.0,0.3),('E5',7.35,0.3),('D5',7.7,0.6),
        ('C5',8.4,0.3),('B4',8.75,0.3),('A4',9.1,0.6),
        ('G4',9.8,1.4),
        ('D5',12.0,0.3),('E5',12.35,0.3),('G5',12.7,0.6),
        ('A5',13.4,0.3),('G5',13.75,0.3),('E5',14.1,0.6),
        ('D5',14.8,0.3),('C5',15.15,0.3),('B4',15.5,0.6),
        ('G4',16.2,0.9),
    ]
    for note_name, start, length in melody:
        if start + length > dur: continue
        f    = NOTES.get(note_name, 440)
        note = piano_note(f, length + 0.4) * 0.3
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out): out[st:st+n] += note

    return lowpass(out, 8500)


def music_garden_ambient(dur=62.0):
    """Garden — bright, breezy, C major with nature feel."""
    out = np.zeros(int(SR * dur))
    # Gentle pad
    for f_name, lvl in [('C3',0.10),('G3',0.08),('E3',0.06)]:
        pad = soft_pad(NOTES[f_name], dur, attack=1.2, release=3.0) * lvl
        out[:len(pad)] += pad

    # High wind-chime melody (pentatonic C: C D E G A)
    penta = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.66, 1318.5]
    rng = np.random.RandomState(12345)
    note_times = np.arange(0, dur - 2.0, 1.8)
    for start in note_times:
        f    = penta[rng.randint(0, len(penta))]
        note = bell_tone(f, 2.5, bright=0.25)
        note = apply_env(note, 0.003, 0.04, 0.7, 1.8) * 0.2
        st   = int(start * SR)
        n    = len(note)
        if st + n <= len(out): out[st:st+n] += note

    # Breeze noise
    breeze = apply_env(lowpass(noise(dur, 'pink'), 400), 2.0, 5.0, 0.5, 5.0) * 0.03
    out[:len(breeze)] += breeze

    return lowpass(out, 7500)


def music_minigame_rally(dur=62.0):
    """Energetic minigame — upbeat, D major, driving."""
    out = np.zeros(int(SR * dur))
    bpm = 140
    beat = 60.0 / bpm

    # Bass pattern
    bass_seq = [('D3',0),('D3',0.5),('A3',1),('G3',1.5),
                ('F3',2),('F3',2.5),('C4',3),('A3',3.5)]
    for note_name, beat_offset in bass_seq:
        for rep in range(int(dur / (4 * beat))):
            start = beat_offset * beat + rep * 4 * beat
            if start > dur: break
            f    = NOTES.get(note_name, 200)
            note = soft_pad(f, beat * 0.85, attack=0.01, release=0.08) * 0.20
            st   = int(start * SR)
            n    = len(note)
            if st + n <= len(out): out[st:st+n] += note

    # Bright lead melody
    lead = [
        ('D5',0.0),('E5',0.5),('F5',1.0),('A5',1.5),
        ('G5',2.0),('F5',2.5),('E5',3.0),('D5',3.5),
        ('C5',4.0),('D5',4.5),('E5',5.0),('G5',5.5),
        ('A5',6.0),('G5',6.5),('F5',7.0),('E5',7.5),
    ]
    for note_name, beat_offset in lead:
        for rep in range(int(dur / (8 * beat))):
            start = beat_offset * beat + rep * 8 * beat
            if start > dur: break
            f    = NOTES.get(note_name, 440)
            note = piano_note(f, beat * 0.8) * 0.28
            st   = int(start * SR)
            n    = len(note)
            if st + n <= len(out): out[st:st+n] += note

    return lowpass(out, 9000)


# ── Generate all assets ───────────────────────────────────────────────────────

def main():
    print("🎵 Generating cozy SFX...")
    sfx_map = {
        "ui_click":          sfx_ui_click,
        "ui_success":        sfx_ui_success,
        "ui_denied":         sfx_ui_denied,
        "pet_penelope":      sfx_pet_penelope,
        "chore_done":        sfx_chore_done,
        "expedition_depart": sfx_expedition_depart,
        "expedition_return": sfx_expedition_return,
        "patch_success":     sfx_patch_success,
        "patch_wrong":       sfx_patch_wrong,
        "match_success":     sfx_match_success,
        "match_fail":        sfx_match_fail,
        "weave_hit":         sfx_weave_hit,
        "weave_miss":        sfx_weave_miss,
        "harvest":           sfx_harvest,
        "star_collect":      sfx_star_collect,
        "obstacle_hit":      sfx_obstacle_hit,
        "craft_complete":    sfx_craft_complete,
        "cooking_complete":  sfx_cooking_complete,
        "new_stuffie":       sfx_new_stuffie,
        "door_open":         sfx_door_open,
    }
    for name, fn in sfx_map.items():
        path = os.path.join(SFX_DIR, f"{name}.ogg")
        audio = fn()
        save_ogg(audio, path, quality=7)

    print("\n🎼 Generating music tracks...")
    music_map = {
        "home_day":       music_home_day,
        "home_evening":   music_home_evening,
        "tower_ambient":  music_tower_ambient,
        "world_map":      music_world_map,
        "garden_ambient": music_garden_ambient,
        "minigame_rally": music_minigame_rally,
    }
    for name, fn in music_map.items():
        path = os.path.join(MUSIC_DIR, f"{name}.ogg")
        audio = fn(dur=62.0)
        save_ogg(audio, path, quality=8)

    print("\n✅ All audio generated!")

if __name__ == "__main__":
    np.random.seed(42)
    main()
