import math
import struct
import sys
import wave
from pathlib import Path

OUT = Path(sys.argv[1])
RATE = 44100
NOTES = {"B3": 246.94, "E4": 329.63, "F#4": 369.99, "G#4": 415.30}
PARTIALS = [(0.5, 0.35, 2.4), (1.0, 1.0, 1.6), (1.19, 0.45, 1.1), (1.5, 0.3, 0.9), (2.0, 0.35, 0.7), (2.74, 0.15, 0.45), (3.76, 0.08, 0.3)]
MELODY = [("G#4", 0.0), ("F#4", 0.7), ("E4", 1.4), ("B3", 2.1), ("B3", 3.4), ("F#4", 4.1), ("G#4", 4.8), ("E4", 5.5)]
LENGTH = 9.5


def bell():
    samples = [0.0] * int(RATE * LENGTH)
    for name, start in MELODY:
        base = NOTES[name]
        offset = int(start * RATE)
        for i in range(int(4.0 * RATE)):
            if offset + i >= len(samples):
                break
            t = i / RATE
            attack = min(1.0, t / 0.004)
            value = sum(amp * math.exp(-t / decay) * math.sin(2 * math.pi * base * ratio * t) for ratio, amp, decay in PARTIALS)
            samples[offset + i] += attack * value
    peak = max(abs(s) for s in samples)
    tail = int(0.4 * RATE)
    with wave.open(str(OUT / "bell.wav"), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        frames = bytearray()
        for i, s in enumerate(samples):
            fade = min(1.0, (len(samples) - i) / tail)
            frames += struct.pack("<h", int(s / peak * 0.85 * fade * 32767))
        out.writeframes(bytes(frames))

bell()
