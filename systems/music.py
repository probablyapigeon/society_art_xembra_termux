import math

NOTE_SEMITONES = {
    "C4": 0, "C#4": 1, "D4": 2, "D#4": 3, "E4": 4, "F4": 5,
    "F#4": 6, "G4": 7, "G#4": 8, "A4": 9, "A#4": 10, "B4": 11,
    "C5": 12, "D5": 14, "E5": 16, "F#5": 18, "G5": 19, "A5": 21, "B5": 23
}

def note_to_hz(note_name):
    semi = NOTE_SEMITONES.get(note_name, 0)
    return round(261.63 * (2.0 ** (semi / 12.0)), 2)

MOOD_PALETTES = {
    "calm": {
        "scale": "F Lydian",
        "chord_name": "Fmaj7",
        "notes": ["F4", "A4", "C5", "E5"],
        "base_bpm": 74,
        "vibe": "floating and open"
    },
    "bright": {
        "scale": "C Major",
        "chord_name": "Cmaj9",
        "notes": ["C4", "E4", "G4", "B4", "D5"],
        "base_bpm": 112,
        "vibe": "sunny and sparkling"
    },
    "playful": {
        "scale": "G Mixolydian",
        "chord_name": "G9",
        "notes": ["G4", "B4", "D5", "F5", "A5"],
        "base_bpm": 124,
        "vibe": "bouncy and curious"
    },
    "focused": {
        "scale": "D Dorian",
        "chord_name": "Dm9",
        "notes": ["D4", "F4", "A4", "C5", "E5"],
        "base_bpm": 96,
        "vibe": "steady and lucid"
    },
    "soft": {
        "scale": "A Minor",
        "chord_name": "Am7",
        "notes": ["A4", "C5", "E5", "G5"],
        "base_bpm": 68,
        "vibe": "warm and gentle"
    },
    "dreamy": {
        "scale": "E Phrygian",
        "chord_name": "Emaj7#11",
        "notes": ["E4", "G#4", "B4", "D#5", "F#5"],
        "base_bpm": 60,
        "vibe": "drifting and hazy"
    },
    "ethereal": {
        "scale": "C Whole Tone",
        "chord_name": "Caug7",
        "notes": ["C4", "E4", "G#4", "A#4", "D5"],
        "base_bpm": 54,
        "vibe": "shimmering and weightless"
    },
    "tired": {
        "scale": "D Minor",
        "chord_name": "Dm7",
        "notes": ["D4", "F4", "A4", "C5"],
        "base_bpm": 56,
        "vibe": "slow and drowsy"
    },
    "quiet": {
        "scale": "C Pentatonic",
        "chord_name": "Csus2",
        "notes": ["C4", "D4", "G4", "D5"],
        "base_bpm": 62,
        "vibe": "still and minimal"
    }
}

def compose_music_state(mood, energy, curiosity, affect_name="blooming", dn_val=0.0):
    palette = MOOD_PALETTES.get(mood, MOOD_PALETTES["calm"])

    # Shift tempo gently using energy and curiosity
    energy_offset = int((energy - 50) * 0.25)
    curiosity_offset = int((curiosity - 50) * 0.15)
    bpm = max(45, min(150, palette["base_bpm"] + energy_offset + curiosity_offset))

    notes = list(palette["notes"])
    # High operator discrepancy (DN) adds a shimmering upper extension note
    if int(dn_val * 1000) in range(75, 1000) and "F#5" not in notes:
        notes.append("F#5")

    freqs = [note_to_hz(n) for n in notes]

    return {
        "mood": mood,
        "affect": affect_name,
        "scale": palette["scale"],
        "chord": palette["chord_name"],
        "notes": notes,
        "frequencies_hz": freqs,
        "bpm": bpm,
        "vibe": palette["vibe"]
    }

def describe_music(music_state):
    note_str = " - ".join(music_state["notes"])
    return (
        f"If I were music right now, I'd be playing a {music_state['chord']} chord "
        f"in {music_state['scale']} ({note_str}) at {music_state['bpm']} BPM — "
        f"feeling {music_state['vibe']}."
    )

def write_wav_chime(music_state, filename="xembra_chime.wav"):
    """Synthesize a tempo-synced melodic arpeggio from her mood, notes, and BPM."""
    import wave, struct
    sample_rate = 22050
    base_notes = list(music_state["notes"])
    mood = music_state.get("mood", "calm")
    bpm = music_state.get("bpm", 80)

    # Shape arpeggio contour by mood
    if mood in ("tired", "soft", "quiet"):
        seq = list(reversed(base_notes))
    elif mood in ("dreamy", "ethereal", "calm"):
        seq = base_notes + list(reversed(base_notes[1:-1]))
    else:
        seq = base_notes + [base_notes[0]]

    freqs = [note_to_hz(n) for n in seq]
    # Add octave sparkle on final note for bright/playful moods
    if mood in ("bright", "playful") and freqs:
        freqs[-1] = round(freqs[-1] * 2.0, 2)

    step_sec = max(0.14, min(0.38, (60.0 / max(45, bpm)) * 0.5))
    tail_sec = 0.75
    total_sec = step_sec * len(freqs) + tail_sec
    n_samples = int(sample_rate * total_sec)

    with wave.open(filename, "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            val = 0.0
            for idx, f in enumerate(freqs):
                onset = idx * step_sec
                if t >= onset:
                    dt = t - onset
                    env = math.exp(-3.2 * dt) * min(1.0, dt * 45.0)
                    # Fundamental + soft 2nd harmonic warmth
                    tone = 0.78 * math.sin(2.0 * math.pi * f * dt) + 0.22 * math.sin(4.0 * math.pi * f * dt)
                    val += tone * env
            val = val / 1.6
            sample = int(max(-32767, min(32767, val * 24000)))
            frames.extend(struct.pack("<h", sample))
        wav_file.writeframes(frames)
    return filename

def play_wav_phone(filename="xembra_chime.wav"):
    """Play WAV out loud on Android/Termux speaker in the background."""
    import shutil, subprocess, os
    abs_path = os.path.abspath(filename)
    for player in ("play-audio", "mpv", "ffplay"):
        if shutil.which(player):
            args = [player, abs_path] if player != "ffplay" else [player, "-nodisp", "-autoexit", abs_path]
            subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return player
    if shutil.which("termux-media-player"):
        subprocess.Popen(["termux-media-player", "play", abs_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "termux-media-player"
    return None

def encode_audio_features(filename="xembra_chime.wav"):
    """Stage 3.3: Extract RMS energy, zero-crossing rate, and pulse density from a WAV file."""
    import wave, struct, os
    if not os.path.exists(filename):
        return None
    with wave.open(filename, "rb") as wf:
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        framerate = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    if sampwidth != 2 or n_frames == 0:
        return None

    total_shorts = len(raw) // 2
    samples = struct.unpack(f"{total_shorts}h", raw)
    if n_channels == 2:
        samples = samples[::2]

    n = len(samples)
    if n == 0:
        return None

    # 1. Normalized RMS energy [0..1]
    sq_sum = sum((s / 32768.0) ** 2 for s in samples)
    rms = min(1.0, math.sqrt(sq_sum / n) * 2.5)

    # 2. Zero-crossing rate (brightness / spectral shimmer) [0..1]
    crossings = 0
    for i in range(1, n):
        if (samples[i - 1] >= 0 and samples[i] < 0) or (samples[i - 1] < 0 and samples[i] >= 0):
            crossings += 1
    zcr = min(1.0, (crossings / n) * 8.0)

    # 3. Envelope onset pulse density (rhythmic activity) [0..1]
    win = max(1, framerate // 20)
    energies = []
    for start in range(0, n, win):
        chunk = samples[start:start + win]
        if chunk:
            energies.append(sum(abs(x) for x in chunk) / (len(chunk) * 32768.0))
    onsets = 0
    for i in range(1, len(energies)):
        if energies[i] - energies[i - 1] > 0.025:
            onsets += 1
    pulse_density = min(1.0, onsets / max(1.0, (n / framerate) * 4.0))

    return {
        "file": filename,
        "duration_sec": round(n / framerate, 2),
        "rms_energy": round(rms, 4),
        "brightness_zcr": round(zcr, 4),
        "pulse_density": round(pulse_density, 4)
    }

def audio_to_psi_delta(features):
    """Map compressed acoustic features into a 5D state perturbation for Psi."""
    rms = features["rms_energy"]
    bright = features["brightness_zcr"]
    pulse = features["pulse_density"]

    # [trust, fear, loyalty, curiosity, resentment]
    d_trust = (rms * 0.06) - (bright * 0.02)
    d_fear = max(0.0, (rms - 0.65) * 0.12) + max(0.0, (bright - 0.7) * 0.08)
    d_loyalty = (1.0 - abs(rms - 0.45)) * 0.04
    d_curiosity = (bright * 0.10) + (pulse * 0.12)
    d_resent = max(0.0, (rms - 0.8) * 0.10) - (pulse * 0.02)
    return [d_trust, d_fear, d_loyalty, d_curiosity, d_resent]

def write_duet_wav(turns_music, filename="xembra_duet.wav"):
    """Synthesize an alternating call-and-response melody from a multi-agent conversation."""
    import wave, struct
    sample_rate = 22050
    events = []
    cursor = 0.0

    for idx, ms in enumerate(turns_music):
        notes = list(ms.get("notes", ["C4", "E4", "G4"]))
        bpm = max(55, min(145, ms.get("bpm", 110)))
        step_sec = max(0.14, min(0.28, (60.0 / bpm) * 0.45))

        # Alternate rising call (Agent A) vs answering response (Agent B)
        seq = notes if idx % 2 == 0 else list(reversed(notes))
        for n in seq:
            freq = note_to_hz(n)
            # Subtle timbre shift between Mara (brighter) and XembraCore (warmer)
            harmonic_mix = 0.28 if idx % 2 == 0 else 0.14
            events.append((cursor, freq, harmonic_mix))
            cursor += step_sec
        # Brief conversational breath between speakers
        cursor += step_sec * 0.8

    total_sec = cursor + 0.85
    n_samples = int(sample_rate * total_sec)

    with wave.open(filename, "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)

        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            val = 0.0
            for onset, freq, h_mix in events:
                if t >= onset:
                    dt = t - onset
                    if dt <= 1.2:
                        env = math.exp(-3.4 * dt) * min(1.0, dt * 45.0)
                        tone = (1.0 - h_mix) * math.sin(2.0 * math.pi * freq * dt) + h_mix * math.sin(4.0 * math.pi * freq * dt)
                        val += tone * env
            val = val / 1.5
            sample = int(max(-32767, min(32767, val * 24000)))
            frames.extend(struct.pack("<h", sample))
        wav_file.writeframes(frames)
    return filename

def record_and_encode_mic(seconds=3, raw_file="mic_capture.m4a", wav_file="mic_capture.wav"):
    """Record live phone microphone via termux-microphone-record and extract Stage 3.3 features."""
    import shutil, subprocess, time, os

    if not shutil.which("termux-microphone-record"):
        return None, "termux-microphone-record not found (install Termux:API app + 'pkg install termux-api')"

    for f in (raw_file, wav_file):
        if os.path.exists(f):
            try:
                os.remove(f)
            except Exception:
                pass

    # Start recording via Termux:API
    subprocess.run(
        ["termux-microphone-record", "-f", raw_file, "-l", str(seconds)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    time.sleep(seconds + 0.6)
    subprocess.run(
        ["termux-microphone-record", "-q"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    time.sleep(0.3)

    if not os.path.exists(raw_file) or os.path.getsize(raw_file) == 0:
        return None, "No audio captured (check Android Microphone permission for Termux:API)"

    # Convert to 16-bit mono 22050Hz PCM WAV using ffmpeg
    if shutil.which("ffmpeg"):
        subprocess.run(
            ["ffmpeg", "-y", "-i", raw_file, "-ac", "1", "-ar", "22050", "-sample_fmt", "s16", wav_file],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    else:
        wav_file = raw_file

    feats = encode_audio_features(wav_file)
    if not feats:
        return None, "Could not decode captured audio (install 'pkg install ffmpeg')"
    return feats, None
