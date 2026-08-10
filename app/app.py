import os
import json
import redis
import psycopg2
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)

# Database connections from environment variables
REDIS_HOST = os.getenv("REDIS_HOST", "redis-service")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres-service")
POSTGRES_DB = os.getenv("POSTGRES_DB", "pulseops")
POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "password")

r = redis.Redis(host=REDIS_HOST, port=6379, db=0, decode_responses=True)

def get_db():
    return psycopg2.connect(
        host=POSTGRES_HOST, database=POSTGRES_DB,
        user=POSTGRES_USER, password=POSTGRES_PASSWORD
    )

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head><title>PulseOps Dashboard</title></head>
<body style="font-family: sans-serif; padding: 20px;">
    <h1>PulseOps Micro-Observability</h1>
    <h3>Add Target URL</h3>
    <form action="/targets" method="POST">
        <input type="url" name="url" placeholder="https://example.com" required>
        <button type="submit">Add Target</button>
    </form>
    <h3>Live Status (from Redis)</h3>
    <ul>
        {% for url, status in targets.items() %}
            <li><strong>{{ url }}</strong>: {{ status }}</li>
        {% endfor %}
    </ul>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def dashboard():
    # Fetch real-time statuses cached in Redis
    keys = r.keys("status:*")
    targets = {}
    for key in keys:
        url = key.replace("status:", "")
        targets[url] = r.get(key)
    return render_template_string(HTML_TEMPLATE, targets=targets)

@app.route("/targets", methods=["POST"])
def add_target():
    url = request.form.get("url") or request.json.get("url")
    if not url:
        return jsonify({"error": "URL required"}), 400
    
    # Save target to PostgreSQL
    conn = get_db()
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS targets (id SERIAL PRIMARY KEY, url TEXT UNIQUE);")
    cur.execute("INSERT INTO targets (url) VALUES (%s) ON CONFLICT DO NOTHING;", (url,))
    conn.commit()
    cur.close()
    conn.close()

    # Push job to Redis queue for the worker
    r.lpush("ping_queue", url)
    return jsonify({"message": f"Target {url} added and queued for monitoring!"}), 201

@app.route("/api/targets", methods=["GET"])
def list_targets():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT url FROM targets;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify([r[0] for r in rows])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)