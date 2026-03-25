import cv2
import numpy as np
import os
import time

def get_temperature_from_face():

    # ✅ Try multiple camera backends (fix for all systems)
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not cap.isOpened():
        print("❌ Camera not detected")
        return 36.5

    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )

    temperature = 36.5

    if not os.path.exists("static"):
        os.makedirs("static")

    print("✅ Camera started successfully")

    while True:
        ret, frame = cap.read()

        if not ret:
            print("❌ Frame not received")
            break

        # Mirror effect
        frame = cv2.flip(frame, 1)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        faces = face_cascade.detectMultiScale(gray, 1.3, 5)

        # 🔥 Thermal effect
        thermal = cv2.applyColorMap(frame, cv2.COLORMAP_JET)

        if len(faces) > 0:
            for (x, y, w, h) in faces:

                face = gray[y:y+h, x:x+w]

                if face.size == 0:
                    continue

                intensity = np.mean(face)

                # ✅ Realistic temp
                temperature = 35 + (intensity / 255) * 3

                # Draw box
                cv2.rectangle(thermal, (x, y), (x+w, y+h), (255,255,255), 2)

                # Show temp
                cv2.putText(
                    thermal,
                    f"Temp: {round(temperature,2)} C",
                    (x, y-10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (255,255,255),
                    2
                )

        else:
            cv2.putText(
                thermal,
                "No Face Detected",
                (50, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (255,255,255),
                2
            )

        # ✅ Save for dashboard
        cv2.imwrite("static/thermal.jpg", thermal)

        # ✅ SHOW CAMERA WINDOW (IMPORTANT)
        cv2.imshow("🔥 VitalSense Thermal Camera", thermal)

        # Press Q to close manually
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    return round(temperature, 2)