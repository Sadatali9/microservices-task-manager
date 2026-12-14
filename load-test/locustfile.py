from locust import HttpUser, task, between
import random

class TaskManagerUser(HttpUser):
    wait_time = between(1, 3)
    host = "http://localhost:5000"

    @task(5)
    def view_homepage(self):
        self.client.get("/")

    @task(3)
    def add_task(self):
        task_num = random.randint(1, 10000)
        self.client.post("/add", data={
            "title": f"Load Test Task {task_num}",
            "description": f"This task was created during load testing - #{task_num}"
        })

    @task(2)
    def view_api_tasks(self):
        self.client.get("/health")

    @task(1)
    def complete_random_task(self):
        self.client.post(f"/complete/{random.randint(1, 100)}")

class APIUser(HttpUser):
    wait_time = between(0.5, 2)
    host = "http://localhost:5001"

    @task(5)
    def get_tasks(self):
        self.client.get("/api/tasks")

    @task(3)
    def create_task(self):
        self.client.post("/api/tasks", json={
            "title": f"API Load Test {random.randint(1, 10000)}",
            "description": "Created during API load testing"
        })

    @task(2)
    def get_stats(self):
        self.client.get("/api/stats")

    @task(1)
    def health_check(self):
        self.client.get("/health")
