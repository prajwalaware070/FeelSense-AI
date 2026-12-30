
from flask import Flask, request, jsonify
from flask_cors import CORS
import pickle
import time
import math
import os

app = Flask(__name__)
CORS(app)

# ---------- LOAD MODEL ----------
MODEL_PATH = os.path.join(os.path.dirname(__file__), "emotion_model.pkl")

with open(MODEL_PATH, "rb") as file:
    model = pickle.load(file)

# ---------- LIVE DATA ----------
latest_data = {
    "hr": 0,
    "gsr": 0,
    "temp": 0,
    "motion": 0,
    "glove": False,
    "emotion": "Disconnected",
    "raw_emotion": "Disconnected",
    "esp_connected": False,
    "sensor_status": "No Data"
}

last_update = 0
history = []

# ---------- EMOTION STABILIZATION ----------
current_emotion = "Analyzing"
pending_emotion = None
pending_count = 0
last_emotion_change = 0

REQUIRED_COUNT = 4
MIN_EMOTION_DURATION = 8


def reset_emotion():
    global current_emotion, pending_emotion
    global pending_count, last_emotion_change

    current_emotion = "Analyzing"
    pending_emotion = None
    pending_count = 0
    last_emotion_change = time.time()


def stabilize_emotion(prediction):
    global current_emotion, pending_emotion
    global pending_count, last_emotion_change

    now = time.time()

    if current_emotion == "Analyzing":
        current_emotion = prediction
        last_emotion_change = now
        return current_emotion

    if prediction == current_emotion:
        pending_emotion = None
        pending_count = 0
        return current_emotion

    if prediction == pending_emotion:
        pending_count += 1
    else:
        pending_emotion = prediction
        pending_count = 1

    if (
        pending_count >= REQUIRED_COUNT
        and now - last_emotion_change >= MIN_EMOTION_DURATION
    ):
        current_emotion = prediction
        pending_emotion = None
        pending_count = 0
        last_emotion_change = now

    return current_emotion


# ---------- RECEIVE ESP32 DATA ----------
@app.route("/data", methods=["POST"])
def receive_data():
    global latest_data, last_update, history

    try:
        data = request.get_json(force=True)

        glove = data.get("glove") is True

        # GLOVE NOT DETECTED
        if not glove:
            latest_data = {
                "hr": 0,
                "gsr": 0,
                "temp": 0,
                "motion": 0,
                "glove": False,
                "emotion": "Disconnected",
                "raw_emotion": "Disconnected",
                "esp_connected": True,
                "sensor_status": "Connected"
            }

            last_update = time.time()
            reset_emotion()

            print("ESP32 connected; glove not detected.")

            return jsonify({
                "status": "success",
                "emotion": "Disconnected"
            })

        # READ SENSOR VALUES
        hr = float(data.get("hr", 0))
        gsr = float(data.get("gsr", 0))
        temp = float(data.get("temp", 0))
        motion = float(data.get("motion", 0))

        values = [hr, gsr, temp, motion]

        if not all(math.isfinite(v) for v in values):
            return jsonify({
                "status": "error",
                "message": "Invalid sensor values"
            }), 400

        last_update = time.time()

        # TEMPERATURE VALIDATION
        if temp <= 0:
            latest_data = {
                "hr": hr,
                "gsr": gsr,
                "temp": temp,
                "motion": motion,
                "glove": True,
                "emotion": "Sensor Error",
                "raw_emotion": "Sensor Error",
                "esp_connected": True,
                "sensor_status": "Temperature unavailable"
            }

            return jsonify({
                "status": "success",
                "emotion": "Sensor Error"
            })

        # MODEL PREDICTION
        features = [[hr, gsr, temp, motion]]

        raw_prediction = str(model.predict(features)[0])

        emotion = stabilize_emotion(raw_prediction)

        # DIAGNOSTIC OUTPUT
        print(
            f"INPUT hr={hr:.2f}, "
            f"gsr={gsr:.2f}, "
            f"temp={temp:.2f}, "
            f"motion={motion:.2f} | "
            f"RAW MODEL={raw_prediction} | "
            f"DISPLAYED={emotion}"
        )

        # MODEL PROBABILITIES
        if hasattr(model, "predict_proba") and hasattr(model, "classes_"):
            try:
                probabilities = model.predict_proba(features)[0]

                ranked = sorted(
                    zip(model.classes_, probabilities),
                    key=lambda x: x[1],
                    reverse=True
                )

                print(
                    "MODEL PROBABILITIES:",
                    ", ".join(
                        f"{label}={prob:.1%}"
                        for label, prob in ranked
                    )
                )

            except Exception as probability_error:
                print(
                    "Probability diagnostic unavailable:",
                    probability_error
                )

        # UPDATE LIVE DATA
        latest_data = {
            "hr": hr,
            "gsr": gsr,
            "temp": temp,
            "motion": motion,
            "glove": True,
            "emotion": emotion,
            "raw_emotion": raw_prediction,
            "esp_connected": True,
            "sensor_status": "Connected"
        }

        # STORE HISTORY
        history.append({
            "time": time.strftime("%H:%M:%S"),
            "hr": hr,
            "gsr": gsr,
            "temp": temp,
            "motion": motion,
            "emotion": emotion,
            "raw_emotion": raw_prediction
        })

        history = history[-100:]

        return jsonify({
            "status": "success",
            "emotion": emotion,
            "raw_emotion": raw_prediction
        })

    except Exception as error:
        print("DATA ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400


# ---------- DASHBOARD DATA ----------
@app.route("/getdata", methods=["GET"])
def get_data():

    connected = (
        last_update > 0
        and time.time() - last_update <= 6
    )

    if not connected:
        return jsonify({
            "hr": 0,
            "gsr": 0,
            "temp": 0,
            "motion": 0,
            "glove": False,
            "emotion": "Disconnected",
            "raw_emotion": "Disconnected",
            "esp_connected": False,
            "sensor_status": "Not Receiving Data"
        })

    result = latest_data.copy()
    result["esp_connected"] = True

    return jsonify(result)


# ---------- HISTORY ----------
@app.route("/history", methods=["GET"])
def get_history():
    return jsonify(history)


# ---------- HOME ----------
@app.route("/", methods=["GET"])
def home():
    return "FeelSense AI Server Running"


# ---------- START SERVER ----------
if __name__ == "__main__":

    print("FEELSENSE SERVER STARTING...")

    app.run(
        host="0.0.0.0",
        port=2020,
        debug=False
    )
