import numpy as np
import wave, struct
from math import cos, pi
import sounddevice as sd
import os
# Standard DTMF frequencies
DTMF_FREQS = {
    '1': (697, 1209), '2': (697, 1336), '3': (697, 1477),
    '4': (770, 1209), '5': (770, 1336), '6': (770, 1477),
    '7': (852, 1209), '8': (852, 1336), '9': (852, 1477),
    '*': (941, 1209), '0': (941, 1336), '#': (941, 1477)
}

RATE = 8000  # sample rate (Hz)
DURATION = 0.5  # default tone duration (seconds)
SILENCE = 0.3   # silence between pressed keys (seconds)

class DTMF:
    def __init__(self, rate=RATE):
        self.rate = rate

    # ============ Tone generation ============
    def generateTone(self, digits, filename):
        tones = []
        for d in digits:
            if d not in DTMF_FREQS:
                raise ValueError(f"Invalid DTMF digit: {d}")
            
            f1, f2 = DTMF_FREQS[d]
            t = np.linspace(0, DURATION, int(self.rate * DURATION), endpoint=False)
            tone = np.sin(2 * np.pi * f1 * t) + np.sin(2 * np.pi * f2 * t)
            tone = tone / np.max(np.abs(tone))  # normalize amplitude
            tones.append(tone)

            # short silence between keys
            silence = np.zeros(int(self.rate * SILENCE))
            tones.append(silence)

        signal = np.concatenate(tones)
        os.makedirs("output", exist_ok=True)   # create output directory if missing
        # save as WAV
        with wave.open('output/'+filename, "w") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(self.rate)
            for s in signal:
                wav_file.writeframes(struct.pack('<h', int(s * 32767)))
        return filename

    # ============ Goertzel algorithm ============
    def goertzel(self, samples, freq):
        n = len(samples)
        k = int(0.5 + ((n * freq) / self.rate))
        w = (2 * pi / n) * k
        cosine = cos(w)
        coeff = 2 * cosine
        q0, q1, q2 = 0, 0, 0
        for sample in samples:
            q0 = coeff * q1 - q2 + sample
            q2, q1 = q1, q0
        return q1**2 + q2**2 - coeff * q1 * q2

    # ============ Tone detection ============
    def detect_dtmf(self, filename):
        FRAME_SIZE = int(0.05 * self.rate)  # 50 ms frame size
        with wave.open(filename, "rb") as wav_file:
            frames = wav_file.readframes(wav_file.getnframes())
            samples = np.frombuffer(frames, dtype=np.int16).astype(float)

        # compute energy per short frame
        energies = []
        for i in range(0, len(samples), FRAME_SIZE):
            frame = samples[i:i+FRAME_SIZE]
            if len(frame) > 0:
                energy = np.sum(frame**2) / len(frame)
                energies.append(energy)

        threshold = np.max(energies) * 0.1  # any energy >10% of max => tone segment

        detected_digits = []
        i = 0
        while i < len(samples):
            frame = samples[i:i+FRAME_SIZE]
            if len(frame) == 0:
                break
            energy = np.sum(frame**2) / len(frame)

            if energy > threshold:
                # accumulate consecutive frames that contain a tone
                tone = []
                while i < len(samples):
                    frame = samples[i:i+FRAME_SIZE]
                    if len(frame) == 0:
                        break
                    e = np.sum(frame**2) / len(frame)
                    if e < threshold:  # tone ended
                        break
                    tone.extend(frame)
                    i += FRAME_SIZE

                # analyze the detected tone
                detected, max_power = None, 0
                for digit, (f1, f2) in DTMF_FREQS.items():
                    p1 = self.goertzel(tone, f1)
                    p2 = self.goertzel(tone, f2)
                    power = p1 + p2
                    if power > max_power:
                        max_power = power
                        detected = digit
                detected_digits.append(detected)
            else:
                i += FRAME_SIZE
        return detected_digits


class LiveDTMF:
    def __init__(self, rate=8000, frame_ms=50):
        self.rate = rate
        self.frame_size = int((frame_ms / 1000) * rate)
        self.detected_digits = []
        self.last_digit = None

    def goertzel(self, samples, freq):
        n = len(samples)
        k = int(0.5 + ((n * freq) / self.rate))
        w = (2 * pi / n) * k
        cosine = cos(w)
        coeff = 2 * cosine
        q0, q1, q2 = 0, 0, 0
        for sample in samples:
            q0 = coeff * q1 - q2 + sample
            q2, q1 = q1, q0
        return q1**2 + q2**2 - coeff * q1 * q2

    def detect_digit(self, chunk):
        detected, max_power = None, 0
        for digit, (f1, f2) in DTMF_FREQS.items():
            p1 = self.goertzel(chunk, f1)
            p2 = self.goertzel(chunk, f2)
            power = p1 + p2
            if power > max_power:
                max_power = power
                detected = digit
        return detected

    def audio_callback(self, indata, frames, time, status):
        samples = indata[:, 0]  # single channel (mono)
        energy = np.sum(samples**2) / len(samples)

        if energy > 0.01:  # basic energy threshold
            digit = self.detect_digit(samples)
            if digit and digit != self.last_digit:  # avoid consecutive duplicates
                self.detected_digits.append(digit)
                self.last_digit = digit
                print("🔎 Detected:", digit)

        else:
            self.last_digit = None  # reset when back to silence

    def start_listening(self):
        with sd.InputStream(channels=1, samplerate=self.rate,
                            blocksize=self.frame_size,
                            callback=self.audio_callback):
            print("🎙️ Listening for DTMF... (Ctrl+C to stop)")
            try:
                while True:
                    pass
            except KeyboardInterrupt:
                print("\n✅ Finished. Sequence:", "".join(self.detected_digits))
                return self.detected_digits