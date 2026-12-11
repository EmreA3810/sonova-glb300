# Sonova — Acoustic Early-Warning and Frequency Monitoring System

**GLB 300 – Section S10 | Group 8 | Abdullah Gül University (LB209)**  
**SDG Alignment:** Primary: SDG 3 (Target 3.d) · Supporting: SDG 9 (Target 9.4)

Sonova is a low-cost classroom prototype designed to monitor short-window A-weighted sound levels (`LAeq,5s`) and dominant frequencies near noisy manufacturing workstations, displaying real-time hearing-protection prompts on a 16x2 LCD.

---

## Repository Structure

```text
.
├── sonova_pc_monitor.py              # Host DSP script (16 kHz mic capture, IEC 61672 A-weighting, FFT, serial)
├── sonova_esp32_lcd/
│   └── sonova_esp32_lcd.ino          # ESP32 firmware driving the 1602A 16x2 LCD in 4-bit write-only mode
├── requirements.txt                  # Python dependencies
└── README.md
```

---

## Architecture & Hardware Wiring

The host PC captures 5-second audio windows (`80,000` samples at `16 kHz`), removes DC offset, computes the dominant frequency via a Hann-windowed FFT, applies bilinear IEC 61672 digital A-weighting, and sends two 16-character lines over USB serial (`115200` baud) to an ESP32 DevKit driving a 1602A 16x2 LCD.

### ESP32 ↔ 1602A LCD Pinout (4-Bit Parallel Write-Only Mode)

| 1602A LCD Pin | Connection | Notes |
| :--- | :--- | :--- |
| `VSS`, `RW`, `K` | `GND` | `RW` tied to `GND` (write-only mode prevents 5 V back-feed to 3.3 V ESP32 GPIOs) |
| `VDD` | `VIN` (5 V) | USB 5 V rail for clear LCD contrast |
| `V0` | Fixed resistor divider to `GND` | Sets contrast bias without a potentiometer |
| `A` | `220 Ω` resistor to `3.3 V` / `5 V` | Backlight anode |
| `RS` | `GPIO 14` | |
| `E` | `GPIO 27` | |
| `D4` – `D7` | `GPIO 26, 25, 33, 32` | Safe general-purpose ESP32 GPIOs |

---

## Setup & Usage

1. **Flash ESP32:** Open `sonova_esp32_lcd/sonova_esp32_lcd.ino` in Arduino IDE, select your ESP32 board and COM port, and upload. The LCD will display `Sonova Ready` / `Waiting PC...`.
2. **Disable OS Audio Enhancements:** In Windows Sound Settings (Recording → Microphone → Properties), disable Automatic Gain Control (AGC) and noise suppression so calibration remains stable.
3. **Install Python Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure COM Port & Run:** Update `SERIAL_PORT` in `sonova_pc_monitor.py` (e.g., `"COM11"`) and run:
   ```bash
   python sonova_pc_monitor.py
   ```

---

## Calibration & Threshold Modes

* **Calibration Procedure:** Place the laptop microphone and a Class 2 reference sound level meter side by side `1.0 m` from the speaker. Measure steady test signals at `70, 75, 80, 85 dBA` and set `CAL_OFFSET_DB` (`+95.0 dB` in our LB209 setup).
* **Warning Thresholds:**
  * **Statutory Workplace Reference:** `< 80 dBA` (`STATUS: SAFE`), `80–84.9 dBA` (`CAUTION: STRAIN`), `≥ 85 dBA` (`DANGER: WEAR PPE`).
  * **Classroom-Safe Demo Mode (active in script):** `70.0 / 75.0 dBA` thresholds to avoid prolonged high-volume exposure in a shared classroom lab.

---

## Verified Prototype Performance (Week 4, LB209)

* **Calibration Accuracy (Class 2 Reference, 70–85 dBA):** `1.20 dB` Mean Absolute Error (target `≤ 3.0 dB`).
* **Classification Accuracy (20 Trials):** `19/20` (`95.0%`), `0` false negatives on `DANGER` (target `≥ 19/20`).
* **End-to-End Alert Latency:** `5.24 s` mean, `5.59 s` max (target `≤ 6.0 s`).
* **Frequency Accuracy (15 Reference Tones, 500–6,000 Hz):** `15/15` within `±3%` (mean error `0.24%`, max `0.62%`).
* **Hardware Cost:** `562.40 TL` actual-cost BOM (within `800 TL` ceiling; excludes shared laptop and Class 2 reference meter).

---

## Limitations & Disclaimer

* **Not a Certified Instrument:** Sonova is an educational classroom prototype, **not** a certified IEC 61672 sound level meter or personal noise dosimeter, and must not be used for legal occupational-noise compliance.
* **Short Measurement Window:** `LAeq,5s` is an immediate prompt trigger and does not replace an 8-hour Time-Weighted Average (TWA) assessment.
* **Laptop-Dependent Processing:** Audio capture and DSP run on the host laptop; a standalone industrial unit would require embedded DSP hardware and field validation under real factory reverberation, dust, and impulse noise.

---

## Team (Group 8)

* **Mert Solmaz** (Electrical & Electronics Engineering)
* **Emre Akdağ** (Computer Engineering)
* **Abdullah Kerem Göktaş** (Industrial Engineering)
* **Firdevs Elanur Bilici** (Psychology)
* **İrem Günaydın** (Economics)
