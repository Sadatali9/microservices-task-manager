from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import requests
import os
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key')

API_SERVICE_URL = os.environ.get('API_SERVICE_URL', 'http://api-service:5001')

REQUEST_COUNT = Counter('frontend_requests_total', 'Total frontend requests', ['method', 'endpoint', 'status'])
REQUEST_LATENCY = Histogram('frontend_request_latency_seconds', 'Frontend request latency', ['endpoint'])

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/health')
def health():
    return jsonify({'status': 'healthy', 'service': 'frontend'}), 200

@app.route('/')
def index():
    start_time = time.time()
    try:
        response = requests.get(f'{API_SERVICE_URL}/api/tasks', timeout=5)
        tasks = response.json() if response.status_code == 200 else []
    except requests.exceptions.RequestException:
        tasks = []
        flash('Could not connect to API service', 'error')

    latency = time.time() - start_time
    REQUEST_LATENCY.labels(endpoint='/').observe(latency)
    REQUEST_COUNT.labels(method='GET', endpoint='/', status='200').inc()
    return render_template('index.html', tasks=tasks)

@app.route('/add', methods=['POST'])
def add_task():
    start_time = time.time()
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()

    if not title:
        flash('Task title is required', 'error')
        return redirect(url_for('index'))

    try:
        response = requests.post(
            f'{API_SERVICE_URL}/api/tasks',
            json={'title': title, 'description': description},
            timeout=5
        )
        if response.status_code == 201:
            flash('Task added successfully', 'success')
        else:
            flash('Failed to add task', 'error')
    except requests.exceptions.RequestException:
        flash('Could not connect to API service', 'error')

    latency = time.time() - start_time
    REQUEST_LATENCY.labels(endpoint='/add').observe(latency)
    REQUEST_COUNT.labels(method='POST', endpoint='/add', status='200').inc()
    return redirect(url_for('index'))

@app.route('/complete/<int:task_id>', methods=['POST'])
def complete_task(task_id):
    try:
        response = requests.put(
            f'{API_SERVICE_URL}/api/tasks/{task_id}',
            json={'status': 'completed'},
            timeout=5
        )
        if response.status_code == 200:
            flash('Task marked as completed', 'success')
        else:
            flash('Failed to update task', 'error')
    except requests.exceptions.RequestException:
        flash('Could not connect to API service', 'error')

    REQUEST_COUNT.labels(method='POST', endpoint='/complete', status='200').inc()
    return redirect(url_for('index'))

@app.route('/delete/<int:task_id>', methods=['POST'])
def delete_task(task_id):
    try:
        response = requests.delete(
            f'{API_SERVICE_URL}/api/tasks/{task_id}',
            timeout=5
        )
        if response.status_code == 200:
            flash('Task deleted successfully', 'success')
        else:
            flash('Failed to delete task', 'error')
    except requests.exceptions.RequestException:
        flash('Could not connect to API service', 'error')

    REQUEST_COUNT.labels(method='POST', endpoint='/delete', status='200').inc()
    return redirect(url_for('index'))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
