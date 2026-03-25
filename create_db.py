import sqlite3
import os

def create_database():

    # ✅ Ensure DB is created in correct folder
    db_path = os.path.join(os.getcwd(), "dialysis.db")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # ==========================
    # CREATE DIALYSIS TABLE
    # ==========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS dialysis_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,

        age INTEGER,
        gender TEXT,
        weight REAL,

        diabetes INTEGER,
        hypertension INTEGER,

        creatinine REAL,
        urea REAL,
        potassium REAL,

        hemoglobin REAL,
        ktv REAL,
        urr REAL,

        prediction TEXT,
        date TEXT
    )
    """)

    # ==========================
    # CREATE USERS TABLE 🔐
    # ==========================
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    # ==========================
    # INSERT DEFAULT USER (SAFE)
    # ==========================
    cursor.execute("SELECT * FROM users WHERE username = ?", ("admin",))
    user = cursor.fetchone()

    if not user:
        cursor.execute("""
        INSERT INTO users (username, password)
        VALUES (?, ?)
        """, ("admin", "admin123"))

        print("✅ Default user created:")
        print("   Username: admin")
        print("   Password: admin123")
    else:
        print("ℹ️ Admin user already exists")

    conn.commit()
    conn.close()

    print("✅ Database setup completed successfully!")
    print(f"📁 Database location: {db_path}")


# ==========================
# RUN FILE
# ==========================
if __name__ == "__main__":
    create_database()