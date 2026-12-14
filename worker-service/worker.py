import psycopg2
import psycopg2.extras
import os
import time
import signal
import sys
from datetime import datetime, timedelta
from prometheus_client import Counter, Gauge, start_http_server

DB_HOST = os.environ.get('DB_HOST', 'postgres')
DB_PORT = os.environ.get('DB_PORT', '5432')
DB_NAME = os.environ.get('DB_NAME', 'taskdb')
DB_USER = os.environ.get('DB_USER', 'taskuser')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'taskpass')
WORKER_INTERVAL = int(os.environ.get('WORKER_INTERVAL', '30'))
METRICS_PORT = int(os.environ.get('METRICS_PORT', '8000'))

TASKS_PROCESSED = Counter('worker_tasks_processed_total', 'Total tasks processed by worker')
STALE_TASKS_CLEANED = Counter('worker_stale_tasks_cleaned_total', 'Stale tasks cleaned by worker')
ACTIVE_TASKS = Gauge('worker_active_tasks', 'Current number of active tasks')
WORKER_CYCLES = Counter('worker_cycles_total', 'Total worker processing cycles')
WORKER_ERRORS = Counter('worker_errors_total', 'Total worker errors')

running = True

def signal_handler(signum, frame):
    global running
    print(f"Received signal {signum}, shutting down gracefully...")
    running = False

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASSWORD
    )

def wait_for_db():
    retries = 30
    while retries > 0 and running:
        try:
            conn = get_db_connection()
            conn.close()
            print("Successfully connected to database")
            return True
        except psycopg2.OperationalError:
            retries -= 1
            print(f"Waiting for database... ({30 - retries}/30)")
            time.sleep(2)
    return False

def process_tasks():
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        cur.execute("SELECT COUNT(*) as count FROM tasks WHERE status='pending'")
        result = cur.fetchone()
        active_count = result['count'] if result else 0
        ACTIVE_TASKS.set(active_count)

        stale_threshold = datetime.now() - timedelta(days=7)
        cur.execute(
            "UPDATE tasks SET status='archived' WHERE status='completed' AND updated_at < %s",
            (stale_threshold,)
        )
        archived = cur.rowcount
        if archived > 0:
            STALE_TASKS_CLEANED.inc(archived)
            print(f"Archived {archived} old completed tasks")

        conn.commit()

        cur.execute("""
            SELECT id, title, status, created_at FROM tasks
            WHERE status='pending'
            ORDER BY created_at ASC LIMIT 10
        """)
        pending_tasks = cur.fetchall()

        for task in pending_tasks:
            print(f"Processing task #{task['id']}: {task['title']}")
            TASKS_PROCESSED.inc()

        cur.close()
        conn.close()
        WORKER_CYCLES.inc()
        print(f"Worker cycle completed. Active tasks: {active_count}")
    except Exception as e:
        WORKER_ERRORS.inc()
        print(f"Error in worker cycle: {e}")

def main():
    print("Starting Worker Service...")
    print(f"Database: {DB_HOST}:{DB_PORT}/{DB_NAME}")
    print(f"Worker interval: {WORKER_INTERVAL}s")

    start_http_server(METRICS_PORT)
    print(f"Metrics server started on port {METRICS_PORT}")

    if not wait_for_db():
        print("Could not connect to database. Exiting.")
        sys.exit(1)

    print("Worker service started successfully")

    while running:
        process_tasks()
        for _ in range(WORKER_INTERVAL):
            if not running:
                break
            time.sleep(1)

    print("Worker service shut down gracefully")

if __name__ == '__main__':
    main()
