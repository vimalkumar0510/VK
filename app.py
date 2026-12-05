import sqlite3
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_PATH = "apps_portal.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL,
            type TEXT DEFAULT 'link',
            logo TEXT DEFAULT '',
            sub TEXT DEFAULT '',
            sort_order INTEGER DEFAULT 0
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES ('admin_pin', '1234')")

    count = c.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
    if count == 0:
        defaults = [
            ("Physics Wallah", "https://www.pw.live", "link", "", "Batches & Notes", 1),
            ("Rojgar With Ankit", "https://rojgarwithankit.co.in", "link", "", "SSC & UP Exams", 2),
            ("Vidyagram", "https://vidyagram.in", "link", "", "Study Portal", 3),
            ("Study With VK", "https://studywithvk.dpdns.org", "link", "", "Main Portal", 4),
        ]
        c.executemany(
            "INSERT INTO apps (name, url, type, logo, sub, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
            defaults
        )
    conn.commit()
    conn.close()

init_db()

def verify_pin(pin):
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key = 'admin_pin'").fetchone()
    conn.close()
    return row and str(pin) == str(row["value"])

@app.route("/api/apps", methods=["GET"])
def get_apps():
    conn = get_db()
    rows = conn.execute("SELECT * FROM apps ORDER BY sort_order ASC, id ASC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.json or {}
    if verify_pin(data.get("pin", "")):
        return jsonify({"success": True})
    return jsonify({"success": False, "error": "Invalid PIN"}), 401

@app.route("/api/admin/apps", methods=["POST"])
def add_app():
    data = request.json or {}
    if not verify_pin(data.get("pin", "")):
        return jsonify({"error": "Unauthorized"}), 401

    name = data.get("name", "").strip()
    url = data.get("url", "").strip()
    app_type = data.get("type", "link").strip().lower()
    if app_type not in ("link", "m3u8", "pdf"):
        app_type = "link"
    logo = data.get("logo", "").strip()
    sub = data.get("sub", "").strip()
    sort_order = int(data.get("sort_order", 0))

    if not name or not url:
        return jsonify({"error": "Name and URL are required"}), 400
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    conn = get_db()
    conn.execute(
        "INSERT INTO apps (name, url, type, logo, sub, sort_order) VALUES (?, ?, ?, ?, ?, ?)",
        (name, url, app_type, logo, sub, sort_order)
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route("/api/admin/apps/<int:app_id>", methods=["PUT"])
def update_app(app_id):
    data = request.json or {}
    if not verify_pin(data.get("pin", "")):
        return jsonify({"error": "Unauthorized"}), 401

    name = data.get("name", "").strip()
    url = data.get("url", "").strip()
    app_type = data.get("type", "link").strip().lower()
    if app_type not in ("link", "m3u8", "pdf"):
        app_type = "link"
    logo = data.get("logo", "").strip()
    sub = data.get("sub", "").strip()
    sort_order = int(data.get("sort_order", 0))

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    conn = get_db()
    conn.execute(
        "UPDATE apps SET name=?, url=?, type=?, logo=?, sub=?, sort_order=? WHERE id=?",
        (name, url, app_type, logo, sub, sort_order, app_id)
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route("/api/admin/apps/<int:app_id>", methods=["DELETE"])
def delete_app(app_id):
    data = request.json or {}
    if not verify_pin(data.get("pin", "")):
        return jsonify({"error": "Unauthorized"}), 401

    conn = get_db()
    conn.execute("DELETE FROM apps WHERE id=?", (app_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route("/api/admin/change-pin", methods=["POST"])
def change_pin():
    data = request.json or {}
    if not verify_pin(data.get("old_pin", "")):
        return jsonify({"error": "Current PIN is wrong"}), 401

    new_pin = str(data.get("new_pin", "")).strip()
    if len(new_pin) < 4:
        return jsonify({"error": "PIN must be at least 4 digits"}), 400

    conn = get_db()
    conn.execute("UPDATE settings SET value=? WHERE key='admin_pin'", (new_pin,))
    conn.commit()
    conn.close()
    return jsonify({"success": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)