import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from unittest.mock import patch, MagicMock
from worker import process_tasks, wait_for_db

@patch('worker.get_db_connection')
def test_process_tasks_success(mock_conn):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = {'count': 5}
    mock_cursor.rowcount = 0
    mock_cursor.fetchall.return_value = [
        {'id': 1, 'title': 'Task 1', 'status': 'pending', 'created_at': '2024-01-01'}
    ]
    mock_conn.return_value.cursor.return_value = mock_cursor
    process_tasks()
    mock_cursor.execute.assert_called()

@patch('worker.get_db_connection')
def test_process_tasks_handles_error(mock_conn):
    mock_conn.side_effect = Exception("DB Error")
    process_tasks()

@patch('worker.get_db_connection')
@patch('worker.time.sleep')
def test_wait_for_db_success(mock_sleep, mock_conn):
    mock_conn.return_value = MagicMock()
    result = wait_for_db()
    assert result is True

@patch('worker.get_db_connection')
@patch('worker.time.sleep')
def test_wait_for_db_retry(mock_sleep, mock_conn):
    mock_conn.side_effect = [Exception("Not ready"), MagicMock()]
    result = wait_for_db()
    assert result is True

@patch('worker.get_db_connection')
def test_process_tasks_archives_old_tasks(mock_conn):
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = {'count': 3}
    mock_cursor.rowcount = 2
    mock_cursor.fetchall.return_value = []
    mock_conn.return_value.cursor.return_value = mock_cursor
    process_tasks()
    assert mock_cursor.execute.call_count >= 2

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
