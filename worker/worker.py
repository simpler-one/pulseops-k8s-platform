import os
import time
import redis
import requests
import psycopg2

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

def ping_target(url):
    try:
        start = time.time()
        res = requests.get(url, timeout=5)
        latency = round((time.time() - start) * 1000, 2)
        status = f"UP ({res.status_code}) - {latency}ms"
    except Exception as e:
        status = f"DOWN ({type(e).__name__})"
    
    # 1. Update real-time cache in Redis
    r.set(f"status:{url}", status)
    print(f"[WORKER] Checked {url} -> {status}")

    # 2. Store historical metric log in Postgres
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS metrics (id SERIAL PRIMARY KEY, url TEXT, status TEXT, checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);")
        cur.execute("INSERT INTO metrics (url, status) VALUES (%s, %s);", (url, status))
        conn.commit()
        cur.close()
        conn.close()
    except Exception as err:
        print(f"[WORKER DB ERROR] {err}")

def run_worker():
    print("[WORKER] Started listening for target monitoring jobs...")
    while True:
        # Check all registered targets from Postgres periodically
        try:
            conn = get_db()
            cur = conn.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS targets (id SERIAL PRIMARY KEY, url TEXT UNIQUE);")
            cur.execute("SELECT url FROM targets;")
            targets = cur.fetchall()
            cur.close()
            conn.close()

            for target in targets:
                ping_target(target[0])
        except Exception as e:
            print(f"[WORKER LOOP ERROR] {e}")

        # Sleep for the interval specified in ConfigMap (default 30s)
        interval = int(os.getenv("CHECK_INTERVAL", "30"))
        time.sleep(interval)

if __name__ == "__main__":
    run_worker()