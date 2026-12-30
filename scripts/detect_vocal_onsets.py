#!/usr/bin/env python3
"""Measure 4/4 beat timestamps and 50ms RMS energy spikes for vocal-locked caption timing."""
import argparse
import librosa
import numpy as np


def main():
    ap = argparse.ArgumentParser(description="Detect beat grid and 50ms RMS vocal entrances.")
    ap.add_argument("--wav", required=True, help="Path to 20s song WAV slice")
    ap.add_argument("--sr", type=int, default=22050)
    args = ap.parse_args()

    y, sr = librosa.load(args.wav, sr=args.sr)
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beats, sr=sr)
    print(f"Tempo: {float(np.atleast_1d(tempo)[0]):.2f} BPM")
    print("Beats (s):", [round(float(t), 3) for t in beat_times])

    hop = int(0.05 * sr)
    onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=True)
    print("Onsets (s):", [round(float(t), 2) for t in onsets])

    rms_peaks = []
    for i in range(0, len(y) - hop, hop):
        val = float(np.sqrt(np.mean(y[i:i + hop] ** 2)))
        rms_peaks.append((round(i / sr, 2), round(val, 3)))
    print("50ms RMS (first 2s):", [x for x in rms_peaks if x[0] <= 2.0])


if __name__ == "__main__":
    main()
