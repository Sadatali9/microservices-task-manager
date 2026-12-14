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

def test_health_endpoint(client):
    response = client.get('/health')
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == 'healthy'
    assert data['service'] == 'frontend'

def test_metrics_endpoint(client):
    response = client.get('/metrics')
    assert response.status_code == 200

@patch('app.requests.get')
def test_index_page_loads(mock_get, client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = []
    mock_get.return_value = mock_response
    response = client.get('/')
    assert response.status_code == 200
    assert b'Task Manager' in response.data

@patch('app.requests.get')
def test_index_shows_tasks(mock_get, client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = [
        {'id': 1, 'title': 'Test Task', 'description': 'Test Desc', 'status': 'pending'}
    ]
    mock_get.return_value = mock_response
    response = client.get('/')
    assert response.status_code == 200
    assert b'Test Task' in response.data

@patch('app.requests.get')
def test_index_handles_api_failure(mock_get, client):
    mock_get.side_effect = Exception("Connection failed")
    response = client.get('/')
    assert response.status_code == 200

@patch('app.requests.post')
def test_add_task(mock_post, client):
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_post.return_value = mock_response
    response = client.post('/add', data={'title': 'New Task', 'description': 'Desc'})
    assert response.status_code == 302

def test_add_task_empty_title(client):
    response = client.post('/add', data={'title': '', 'description': ''})
    assert response.status_code == 302

@patch('app.requests.put')
def test_complete_task(mock_put, client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_put.return_value = mock_response
    response = client.post('/complete/1')
    assert response.status_code == 302

@patch('app.requests.delete')
def test_delete_task(mock_delete, client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_delete.return_value = mock_response
    response = client.post('/delete/1')
    assert response.status_code == 302

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
