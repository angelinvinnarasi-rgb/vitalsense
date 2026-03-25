from flask import Flask, render_template, request, redirect, jsonify, session
import pickle
import numpy as np
import sqlite3
from datetime import datetime
import threading
import matplotlib.pyplot as plt
import os

# CAMERA FUNCTION
from camera import get_temperature_from_face

app = Flask(__name__)
app.secret_key = "vitalsense_secret_key"

# ==========================
# LOAD MODEL
# ==========================
model = pickle.load(open("dialysis_model.pkl", "rb"))
label_encoder = pickle.load(open("label_encoder.pkl", "rb"))
encoders = pickle.load(open("encoders.pkl", "rb"))

# ==========================
# GLOBAL VALUES
# ==========================
temperature_value = 36.5
camera_running = False
lock = threading.Lock()   # ✅ thread safety

smartwatch_data = {
    "heart_rate": 72,
    "temperature": 36.5
}

# ==========================
# HOME
# ==========================
@app.route('/')
def home():
    return render_template("index.html")

# ==========================
# LOGIN
# ==========================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("dialysis.db")
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=? AND password=?", 
                       (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user'] = username
            return redirect('/dashboard')
        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")

# ==========================
# SIGNUP
# ==========================
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect("dialysis.db")
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )
            conn.commit()
            conn.close()

            return render_template(
                "login.html",
                success="Account created successfully!"
            )

        except sqlite3.IntegrityError:
            conn.close()
            return render_template(
                "signup.html",
                error="Username already exists"
            )

    return render_template("signup.html")

# ==========================
# LOGOUT
# ==========================
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

# ==========================
# DASHBOARD
# ==========================
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect('/login')
    return render_template("dashboard.html")

# ==========================
# CAMERA THREAD
# ==========================
def run_camera():
    global temperature_value, camera_running

    with lock:
        if camera_running:
            return
        camera_running = True

    try:
        temp = get_temperature_from_face()
        temperature_value = temp
    except Exception as e:
        print("Camera Error:", e)
    finally:
        camera_running = False


@app.route('/get_temperature')
def get_temperature():
    if not camera_running:
        thread = threading.Thread(target=run_camera)
        thread.daemon = True
        thread.start()

    return jsonify({"status": "camera_started"})


@app.route('/get_temp_value')
def get_temp_value():
    return jsonify({
        "temperature": round(temperature_value, 2),
        "camera": camera_running
    })

# ==========================
# SMARTWATCH API
# ==========================
@app.route('/smartwatch', methods=['POST'])
def smartwatch():
    global smartwatch_data

    data = request.json

    smartwatch_data["heart_rate"] = data.get("heart_rate", 72)
    smartwatch_data["temperature"] = data.get("temperature", 36.5)

    print("📡 Smartwatch:", smartwatch_data)

    return jsonify({"status": "received"})


@app.route('/get_smartwatch')
def get_smartwatch():
    return jsonify(smartwatch_data)

# ==========================
# PREDICTION
# ==========================
@app.route('/predict', methods=['POST'])
def predict():

    if 'user' not in session:
        return redirect('/login')

    form = request.form

    try:
        age = int(form['age'])
        weight = float(form['weight'])
        gender_text = form['gender']

        diabetes = int(form['diabetes'])
        hypertension = int(form['hypertension'])

        creatinine = float(form['creatinine'])
        urea = float(form['urea'])
        potassium = float(form['potassium'])
        hemoglobin = float(form['hemoglobin'])
        ktv = float(form['ktv'])
        urr = float(form['urr'])
    except:
        return render_template("dashboard.html", result="Invalid Input")

    # Encoding
    try:
        gender = encoders['gender'].transform([gender_text])[0]
    except:
        gender = 0

    kidney_failure_cause = encoders['kidney_failure_cause'].transform(['Other'])[0]
    dialysate_composition = encoders['dialysate_composition'].transform(['Customized'])[0]
    vascular_access_type = encoders['vascular_access_type'].transform(['Graft'])[0]
    dialyzer_type = encoders['dialyzer_type'].transform(['Low-flux'])[0]

    input_data = [
        age, gender, weight, diabetes, hypertension,
        kidney_failure_cause,
        120, 130, 110,
        80,
        creatinine, urea, potassium,
        hemoglobin,
        35,
        4.0,
        4,
        3,
        dialysate_composition,
        vascular_access_type,
        dialyzer_type,
        ktv,
        urr,
        500,
        70,
        400
    ]

    prediction = model.predict([input_data])
    result = label_encoder.inverse_transform(prediction)[0]

    # Save to DB
    conn = sqlite3.connect("dialysis.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO dialysis_records (
        age, gender, weight, diabetes, hypertension,
        creatinine, urea, potassium,
        hemoglobin, ktv, urr,
        prediction, date
    )
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        age, gender_text, weight, diabetes, hypertension,
        creatinine, urea, potassium,
        hemoglobin, ktv, urr,
        result, datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()

    return render_template("dashboard.html", result=result)

# ==========================
# RECORDS
# ==========================
@app.route('/records')
def records():
    if 'user' not in session:
        return redirect('/login')

    conn = sqlite3.connect("dialysis.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM dialysis_records")
    data = cursor.fetchall()

    conn.close()

    return render_template("records.html", records=data)

# ==========================
# DELETE
# ==========================
@app.route('/delete/<int:id>')
def delete(id):
    if 'user' not in session:
        return redirect('/login')

    conn = sqlite3.connect("dialysis.db")
    cursor = conn.cursor()

    cursor.execute("DELETE FROM dialysis_records WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect('/records')

# ==========================
# GRAPH
# ==========================
@app.route('/graph')
def graph():
    if 'user' not in session:
        return redirect('/login')

    conn = sqlite3.connect("dialysis.db")
    cursor = conn.cursor()

    cursor.execute("SELECT date, creatinine FROM dialysis_records")
    data = cursor.fetchall()

    conn.close()

    if not data:
        return "No data available"

    dates = [row[0] for row in data]
    values = [row[1] for row in data]

    plt.figure(figsize=(10,5))
    plt.plot(dates, values, marker='o')
    plt.xticks(rotation=45)
    plt.tight_layout()

    if not os.path.exists("static"):
        os.makedirs("static")

    plt.savefig("static/graph.png")
    plt.close()

    return render_template("graph.html")

# ==========================
# RUN
# ==========================
if __name__ == "__main__":
    app.run(debug=True)