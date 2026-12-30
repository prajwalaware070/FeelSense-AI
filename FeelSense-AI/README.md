# FeelSense AI – Wearable Emotion Monitoring Prototype

## Overview
FeelSense is an academic wearable prototype that sends sensor-related readings from an ESP32 to a Python Flask backend. A Random Forest classifier predicts one of six dataset labels, and a browser dashboard displays the latest readings and prediction. This is an experimental demonstration, not a medical or psychological assessment tool.

## Emotion labels
Happy, Sad, Nervous, Anxiety, Anger and Sleepy.

## System architecture
GSR input + estimated/simulated values → ESP32 → Wi-Fi/HTTP → Flask API → Random Forest model → Web dashboard.

## Hardware and current signal status
- ESP32 development board: active.
- GSR sensor on GPIO 34: physical input used by the current firmware.
- Heart rate: estimated/simulated in the current demo; not a verified pulse measurement.
- Temperature: simulated in the current demo; the MCP9808 is not active in this firmware.
- Motion: simulated in the current demo; the MPU6050 is not active in this firmware.

## Repository structure
```text
FeelSense-AI/
├── ESP32/FeelSense_ESP32/       # ESP32 firmware and safe config template
├── ML_MODE/                     # Flask API, model, dataset and training script
├── Website/                     # Dashboard frontend
├── docs/                        # Add circuit and architecture diagrams here
├── screenshots/                 # Add genuine project screenshots here
├── requirements.txt
├── .gitignore
└── README.md
```

## Setup
### 1. Python backend
Use Python 3.10 or 3.11 if possible. From the repository root:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ML_MODE
python app.py
```
The Flask server listens on port `2020`. Keep the terminal running.

### 2. ESP32 firmware
1. Open `ESP32/FeelSense_ESP32/FeelSense_ESP32.ino` in Arduino IDE.
2. Copy `secrets.example.h` to a new file named `secrets.h` in the same folder.
3. Enter your Wi-Fi name, Wi-Fi password, and computer's current LAN IP in `secrets.h`.
4. Ensure the computer and ESP32 are on the same Wi-Fi network.
5. Select the correct ESP32 board and port, then upload.
6. `secrets.h` is ignored by Git and must never be committed.

### 3. Dashboard
Open `Website/index.html` in a browser on the same computer as the Flask server. The current frontend points to `http://127.0.0.1:2020`. If viewing from another device, configure the frontend to use the computer's LAN IP instead.

## API endpoints
- `POST /data` – receives `hr`, `gsr`, `temp`, `motion`, and `glove`.
- `GET /getdata` – returns latest readings and prediction.
- `GET /history` – returns recent prediction history.
- `GET /` – backend health message.

## Machine-learning dataset and known limitation
The included spreadsheet has 1,200 rows, with 200 examples for each of the six labels. The current training script uses `hr`, `gsr`, `temp`, and `motion` as features.

A preliminary range check found a mismatch between training data and current ESP32 demo values: dataset GSR spans about 901–3193 while live GSR has been around 3790; dataset motion spans about 5059–44945 while the current firmware simulates 0–10. This can cause unreliable predictions, including repeated prediction of one class. Align feature definitions, units and ranges before claiming reliable classification. Do not force or randomly cycle emotion labels to make the dashboard appear varied.

## Model training
From the `ML_MODE` folder, run:
```bash
python ml_model.py
```
This retrains and overwrites `emotion_model.pkl`. Evaluate the model on a held-out test set and validate it with representative real sensor data before reporting performance.

## Privacy and safety
Do not commit Wi-Fi passwords, API keys, access tokens, personal information, or private network configuration. The `.gitignore` excludes the local ESP32 `secrets.h` file. Review all files before pushing. Emotion predictions are experimental labels and must not be used for diagnosis, treatment, or high-stakes decisions.

## Future work
- Integrate and validate working pulse, temperature and motion sensors.
- Calibrate GSR and document its units and acquisition method.
- Rebuild/validate the dataset using representative sensor readings.
- Evaluate per-class precision, recall, F1-score and confusion matrix.
- Add circuit diagrams, prototype photographs and a demonstration video.
