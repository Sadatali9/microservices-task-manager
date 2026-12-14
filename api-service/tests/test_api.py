import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from unittest.mock import patch, MagicMock
from app import app

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_health_endpoint_db_down(client):
    with patch('app.get_db_connection', side_effect=Exception("DB down")):
        response = client.get('/health')
        assert response.status_code == 503

@patch('app.get_db_connection')
def test_health_endpoint_db_up(mock_conn, client):
    mock_conn.return_value = MagicMock()
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'

def test_metrics_endpoint(client):
    response = client.get('/metrics')
    assert response.status_code == 200

@patch('app.get_db_connection')
def test_get_tasks(mock_conn, client):
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [
        {'id': 1, 'title': 'Task 1', 'description': 'Desc', 'status': 'pending', 'created_at': None}
    ]
    mock_conn.return_value.cursor.return_value = mock_cursor
    response = client.get('/api/tasks')
    assert response.status_code == 200

@patch('app.get_db_connection')
def test_create_task(mock_conn, client):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = {
        'id': 1, 'title': 'New Task', 'description': 'Desc',
        'status': 'pending', 'created_at': None
    }
    mock_conn.return_value.cursor.return_value = mock_cursor
    response = client.post('/api/tasks', json={'title': 'New Task', 'description': 'Desc'})
    assert response.status_code == 201

def test_create_task_no_title(client):
    response = client.post('/api/tasks', json={'description': 'No title'})
    assert response.status_code == 400

def test_create_task_no_body(client):
    response = client.post('/api/tasks', content_type='application/json')
    assert response.status_code == 400

@patch('app.get_db_connection')
def test_update_task(mock_conn, client):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = {
        'id': 1, 'title': 'Task', 'description': 'Desc', 'status': 'completed'
    }
    mock_conn.return_value.cursor.return_value = mock_cursor
    response = client.put('/api/tasks/1', json={'status': 'completed'})
    assert response.status_code == 200

@patch('app.get_db_connection')
def test_update_task_not_found(mock_conn, client):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = None
    mock_conn.return_value.cursor.return_value = mock_cursor
    response = client.put('/api/tasks/999', json={'status': 'completed'})
    assert response.status_code == 404

@patch('app.get_db_connection')
def test_delete_task(mock_conn, client):
    mock_cursor = MagicMock()
    mock_cursor.rowcount = 1
    mock_conn.return_value.cursor.return_value = mock_cursor
    response = client.delete('/api/tasks/1')
    assert response.status_code == 200

@patch('app.get_db_connection')
def test_delete_task_not_found(mock_conn, client):
    mock_cursor = MagicMock()
    mock_cursor.rowcount = 0
    mock_conn.return_value.cursor.return_value = mock_cursor
    response = client.delete('/api/tasks/999')
    assert response.status_code == 404

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
