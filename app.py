import os, json, sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cloud-arena-secret-key-2026")
S3_BUCKET = os.environ.get("S3_BUCKET_NAME", "")

def get_db():
    conn = sqlite3.connect("cloudarena.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("CREATE TABLE IF NOT EXISTS players (id INTEGER PRIMARY KEY AUTOINCREMENT, gamer_tag TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, best_score INTEGER DEFAULT 0)")
    conn.execute("CREATE TABLE IF NOT EXISTS matches (id INTEGER PRIMARY KEY AUTOINCREMENT, gamer_tag TEXT NOT NULL, score INTEGER NOT NULL, s3_key TEXT, played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    conn.commit()
    conn.close()

init_db()

def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "gamer_tag" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrap

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        tag = request.form.get("gamer_tag", "").strip()
        pw = request.form.get("password", "").strip()
        if not tag or not pw:
            flash("Gamer Tag and password required.")
            return redirect(url_for("register"))
        try:
            conn = get_db()
            conn.execute("INSERT INTO players (gamer_tag, password_hash) VALUES (?, ?)", (tag, generate_password_hash(pw)))
            conn.commit()
            conn.close()
            flash("Player registered! Log in to enter the arena.")
            return redirect(url_for("login"))
        except Exception:
            flash("Gamer Tag already taken.")
            return redirect(url_for("register"))
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        tag = request.form.get("gamer_tag", "").strip()
        pw = request.form.get("password", "").strip()
        conn = get_db()
        player = conn.execute("SELECT * FROM players WHERE gamer_tag = ?", (tag,)).fetchone()
        conn.close()
        if player and check_password_hash(player["password_hash"], pw):
            session["gamer_tag"] = player["gamer_tag"]
            return redirect(url_for("arena"))
        flash("Invalid Gamer Tag or password.")
        return redirect(url_for("login"))
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def arena():
    return render_template("game.html", gamer_tag=session["gamer_tag"], db_mode="SQLite3 + AWS", s3_enabled=bool(S3_BUCKET))

@app.route("/api/score", methods=["POST"])
@login_required
def submit_score():
    tag = session["gamer_tag"]
    data = request.get_json(silent=True) or {}
    score = int(data.get("score", 0))
    s3_key = ""
    if S3_BUCKET:
        try:
            import boto3
            s3_key = f"replays/{tag}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            boto3.client("s3").put_object(Bucket=S3_BUCKET, Key=s3_key, Body=json.dumps({"gamer_tag": tag, "score": score}), ContentType="application/json")
        except Exception as e:
            s3_key = f"s3_error:{e}"
    conn = get_db()
    row = conn.execute("SELECT best_score FROM players WHERE gamer_tag = ?", (tag,)).fetchone()
    if row and score > row["best_score"]:
        conn.execute("UPDATE players SET best_score = ? WHERE gamer_tag = ?", (score, tag))
    conn.execute("INSERT INTO matches (gamer_tag, score, s3_key) VALUES (?, ?, ?)", (tag, score, s3_key))
    conn.commit()
    conn.close()
    return jsonify({"status": "saved", "score": score, "s3_archive": s3_key})

@app.route("/api/leaderboard", methods=["GET"])
def leaderboard():
    conn = get_db()
    rows = [dict(r) for r in conn.execute("SELECT gamer_tag, best_score FROM players ORDER BY best_score DESC LIMIT 10").fetchall()]
    conn.close()
    return jsonify(rows)

@app.route("/privacy")
def privacy():
    return "<h1>Cloud Arena Privacy Policy</h1><p>Only your Gamer Tag and scores are stored for the leaderboard.</p>"

@app.route("/.well-known/assetlinks.json")
def assetlinks():
    return send_from_directory("static/.well-known", "assetlinks.json")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
