"""
Sonova PC Microphone Acoustic Monitor (5-second LAeq,5s & Dominant Frequency)
Captures 16 kHz audio from the PC microphone, applies DC removal, Hann window,
FFT peak detection, and IEC 61672 digital A-weighting, then sends formatted
16-character warning lines to the ESP32 over USB serial.

Dependencies:
    pip install sounddevice numpy scipy pyserial
"""

import time
import numpy as np
import sounddevice as sd
from scipy.signal import bilinear, lfilter
import serial

# --- Configuration ---
SAMPLE_RATE = 16000       # Hz
WINDOW_SEC = 5.0          # 5-second analysis window (80,000 samples)
SERIAL_PORT = "COM11"     # Silicon Labs CP210x USB to UART Bridge (ESP32)
BAUD_RATE = 115200
USE_SERIAL = True         # Set False to test on PC without ESP32 connected

# Calibration offset determined against Class 2 reference meter in LB209:
# dBA_Sonova = dBA_raw + CAL_OFFSET_DB
CAL_OFFSET_DB = 95.0      # Placeholder; adjust during Phase 4 calibration


def a_weighting_coeffs(fs: int):
    """Design digital IEC 61672 A-weighting filter via bilinear transform."""
    f1 = 20.598997
    f2 = 107.65265
    f3 = 737.86223
    f4 = 12194.217
    a1000 = 1.9997

    nums = [(2 * np.pi * f4) ** 2 * (10 ** (a1000 / 20.0)), 0, 0, 0, 0]
    dens = np.polymul(
        [1, 4 * np.pi * f4, (2 * np.pi * f4) ** 2],
        [1, 4 * np.pi * f1, (2 * np.pi * f1) ** 2],
    )
    dens = np.polymul(dens, [1, 2 * np.pi * f3])
    dens = np.polymul(dens, [1, 2 * np.pi * f2])
    return bilinear(nums, dens, fs)


def format_lcd_lines(dba: float, dom_freq: float):
    """Format 16-character lines matching Final Proposal specification."""
    if dom_freq >= 1000.0:
        freq_str = f"F:{dom_freq / 1000.0:.1f}kHz"
    else:
        freq_str = f"F:{int(round(dom_freq))}Hz"

    line1 = f"{int(round(dba))}dBA {freq_str}"[:16]

    if dba < 70.0:
        line2 = "STATUS: SAFE"
    elif dba < 75.0:
        line2 = "CAUTION: STRAIN"
    else:
        line2 = "DANGER: WEAR PPE"

    return line1, line2


def analyze_window(samples: np.ndarray, fs: int, b, a):
    """Return (raw_dba, calibrated_dba, dominant_freq_hz, clipped)."""
    clipped = bool(np.max(np.abs(samples)) >= 0.99)

    # 1. DC offset removal
    sig = samples - np.mean(samples)

    # 2. Dominant frequency via Hann-windowed FFT
    n = len(sig)
    window = np.hanning(n)
    spectrum = np.abs(np.fft.rfft(sig * window))
    freqs = np.fft.rfftfreq(n, d=1.0 / fs)
    # Ignore DC/sub-20 Hz rumble when picking dominant peak
    valid_mask = freqs >= 20.0
    valid_idx = np.where(valid_mask)[0]
    peak_idx = valid_idx[int(np.argmax(spectrum[valid_idx]))]
    dom_freq = float(freqs[peak_idx])

    # 3. Digital A-weighting and LAeq,5s estimate
    weighted = lfilter(b, a, sig)
    rms = float(np.sqrt(np.mean(weighted ** 2)) + 1e-12)
    raw_dba = 20.0 * np.log10(rms)
    cal_dba = raw_dba + CAL_OFFSET_DB

    return raw_dba, cal_dba, dom_freq, clipped


def main():
    b, a = a_weighting_coeffs(SAMPLE_RATE)
    n_samples = int(SAMPLE_RATE * WINDOW_SEC)

    ser = None
    if USE_SERIAL:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1.0)
        time.sleep(2.0)  # Wait for ESP32 reset on serial open

    print(f"Sonova PC Monitor started | fs={SAMPLE_RATE} Hz | window={WINDOW_SEC} s")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            t0 = time.perf_counter()
            rec = sd.rec(n_samples, samplerate=SAMPLE_RATE, channels=1, dtype="float32")
            sd.wait()
            samples = rec[:, 0]

            raw_dba, cal_dba, dom_freq, clipped = analyze_window(samples, SAMPLE_RATE, b, a)
            line1, line2 = format_lcd_lines(cal_dba, dom_freq)

            if ser is not None:
                cmd = f"L:{line1}|{line2}\n"
                ser.write(cmd.encode("ascii", errors="replace"))

            elapsed = time.perf_counter() - t0
            clip_flag = " [CLIPPING!]" if clipped else ""
            print(
                f"raw={raw_dba:6.2f} dB | cal={cal_dba:5.1f} dBA | "
                f"freq={dom_freq:7.1f} Hz | cycle={elapsed:.2f}s{clip_flag} -> "
                f"[{line1}] / [{line2}]"
            )
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        if ser is not None:
            ser.close()


if __name__ == "__main__":
    main()
