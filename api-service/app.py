from flask import Flask, request, jsonify
import psycopg2
import psycopg2.extras
import os
import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

DB_HOST = os.environ.get('DB_HOST', 'postgres')
DB_PORT = os.environ.get('DB_PORT', '5432')
DB_NAME = os.environ.get('DB_NAME', 'taskdb')
DB_USER = os.environ.get('DB_USER', 'taskuser')
DB_PASSWORD = os.environ.get('DB_PASSWORD', 'taskpass')

REQUEST_COUNT = Counter('api_requests_total', 'Total API requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('api_request_latency_seconds', 'API request latency', ['endpoint'])
DB_OPERATIONS = Counter('api_db_operations_total', 'Total database operations', ['operation'])

def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASSWORD
    )

def init_db():
    retries = 30
    while retries > 0:
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS tasks (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(255) NOT NULL,
                    description TEXT,
                    status VARCHAR(50) DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()
            cur.close()
            conn.close()
            print("Database initialized successfully")
            return
        except psycopg2.OperationalError:
            retries -= 1
            print(f"Waiting for database... ({30 - retries}/30)")
            time.sleep(2)
    print("Failed to connect to database after 30 retries")

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/health')
def health():
    try:
        conn = get_db_connection()
        conn.close()
        return jsonify({'status': 'healthy', 'service': 'api-service', 'database': 'connected'}), 200
    except Exception:
        return jsonify({'status': 'unhealthy', 'service': 'api-service', 'database': 'disconnected'}), 503

@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    start_time = time.time()
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute('SELECT id, title, description, status, created_at FROM tasks ORDER BY created_at DESC')
        tasks = cur.fetchall()
        cur.close()
        conn.close()
        for task in tasks:
            if task.get('created_at'):
                task['created_at'] = task['created_at'].isoformat()
        DB_OPERATIONS.labels(operation='select').inc()
        REQUEST_COUNT.labels(method='GET', endpoint='/api/tasks', status='200').inc()
        return jsonify(tasks), 200
    except Exception as e:
        REQUEST_COUNT.labels(method='GET', endpoint='/api/tasks', status='500').inc()
        return jsonify({'error': str(e)}), 500
    finally:
        REQUEST_LATENCY.labels(endpoint='/api/tasks').observe(time.time() - start_time)

@app.route('/api/tasks', methods=['POST'])
def create_task():
    start_time = time.time()
    try:
        data = request.get_json()
        if not data or not data.get('title'):
            return jsonify({'error': 'Title is required'}), 400
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            'INSERT INTO tasks (title, description) VALUES (%s, %s) RETURNING id, title, description, status, created_at',
            (data['title'], data.get('description', ''))
        )
        task = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        if task.get('created_at'):
            task['created_at'] = task['created_at'].isoformat()
        DB_OPERATIONS.labels(operation='insert').inc()
        REQUEST_COUNT.labels(method='POST', endpoint='/api/tasks', status='201').inc()
        return jsonify(task), 201
    except Exception as e:
        REQUEST_COUNT.labels(method='POST', endpoint='/api/tasks', status='500').inc()
        return jsonify({'error': str(e)}), 500
    finally:
        REQUEST_LATENCY.labels(endpoint='/api/tasks').observe(time.time() - start_time)

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
def update_task(task_id):
    start_time = time.time()
    try:
        data = request.get_json()
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            'UPDATE tasks SET status=%s, updated_at=CURRENT_TIMESTAMP WHERE id=%s RETURNING id, title, description, status',
            (data.get('status', 'pending'), task_id)
        )
        task = cur.fetchone()
        conn.commit()
        cur.close()
        conn.close()
        if task is None:
            return jsonify({'error': 'Task not found'}), 404
        DB_OPERATIONS.labels(operation='update').inc()
        REQUEST_COUNT.labels(method='PUT', endpoint='/api/tasks', status='200').inc()
        return jsonify(task), 200
    except Exception as e:
        REQUEST_COUNT.labels(method='PUT', endpoint='/api/tasks', status='500').inc()
        return jsonify({'error': str(e)}), 500
    finally:
        REQUEST_LATENCY.labels(endpoint='/api/tasks').observe(time.time() - start_time)

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    start_time = time.time()
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('DELETE FROM tasks WHERE id=%s', (task_id,))
        conn.commit()
        deleted = cur.rowcount
        cur.close()
        conn.close()
        if deleted == 0:
            return jsonify({'error': 'Task not found'}), 404
        DB_OPERATIONS.labels(operation='delete').inc()
        REQUEST_COUNT.labels(method='DELETE', endpoint='/api/tasks', status='200').inc()
        return jsonify({'message': 'Task deleted successfully'}), 200
    except Exception as e:
        REQUEST_COUNT.labels(method='DELETE', endpoint='/api/tasks', status='500').inc()
        return jsonify({'error': str(e)}), 500
    finally:
        REQUEST_LATENCY.labels(endpoint='/api/tasks').observe(time.time() - start_time)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute('''
            SELECT
                COUNT(*) as total,
                COUNT(*) FILTER (WHERE status='pending') as pending,
                COUNT(*) FILTER (WHERE status='completed') as completed
            FROM tasks
        ''')
        stats = cur.fetchone()
        cur.close()
        conn.close()
        return jsonify(stats), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5001))
    app.run(host='0.0.0.0', port=port, debug=False)
