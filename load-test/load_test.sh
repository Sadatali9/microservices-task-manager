#!/bin/bash
# Load Testing Script for Task Manager Application
# Uses kubectl run to generate load within the Kubernetes cluster

echo "============================================"
echo "LOAD TESTING - Task Manager Application"
echo "============================================"

NAMESPACE="taskmanager"
FRONTEND_SVC="frontend"
API_SVC="api-service"

echo ""
echo "=== Phase 1: Light Load (10 concurrent requests) ==="
echo "Starting light load test..."
kubectl run load-light --image=busybox -n $NAMESPACE --restart=Never --rm -i --timeout=120s -- /bin/sh -c '
    echo "Starting light load test..."
    for i in $(seq 1 100); do
        wget -q -O- http://frontend:5000/health > /dev/null 2>&1 &
        if [ $((i % 10)) -eq 0 ]; then
            wait
            echo "Completed $i requests"
        fi
    done
    wait
    echo "Light load test completed: 100 requests"
' || true

echo ""
echo "Current HPA status after light load:"
kubectl get hpa -n $NAMESPACE
echo ""

sleep 30

echo ""
echo "=== Phase 2: Medium Load (50 concurrent requests) ==="
echo "Starting medium load test..."
kubectl run load-medium --image=busybox -n $NAMESPACE --restart=Never --rm -i --timeout=180s -- /bin/sh -c '
    echo "Starting medium load test..."
    for i in $(seq 1 500); do
        wget -q -O- http://frontend:5000/ > /dev/null 2>&1 &
        wget -q -O- http://api-service:5001/api/tasks > /dev/null 2>&1 &
        if [ $((i % 50)) -eq 0 ]; then
            wait
            echo "Completed $i request pairs"
        fi
    done
    wait
    echo "Medium load test completed: 1000 total requests"
' || true

echo ""
echo "Current HPA status after medium load:"
kubectl get hpa -n $NAMESPACE
echo ""
echo "Pod count:"
kubectl get pods -n $NAMESPACE -l app=frontend --no-headers | wc -l
echo " frontend pods"
kubectl get pods -n $NAMESPACE -l app=api-service --no-headers | wc -l
echo " api-service pods"

sleep 30

echo ""
echo "=== Phase 3: Heavy Load (100 concurrent requests) ==="
echo "Starting heavy load test..."
kubectl run load-heavy --image=busybox -n $NAMESPACE --restart=Never --rm -i --timeout=300s -- /bin/sh -c '
    echo "Starting heavy load test..."
    for i in $(seq 1 1000); do
        wget -q -O- http://frontend:5000/ > /dev/null 2>&1 &
        wget -q -O- http://api-service:5001/api/tasks > /dev/null 2>&1 &
        wget -q -O- http://api-service:5001/api/stats > /dev/null 2>&1 &
        if [ $((i % 100)) -eq 0 ]; then
            wait
            echo "Completed $i request triplets"
        fi
    done
    wait
    echo "Heavy load test completed: 3000 total requests"
' || true

echo ""
echo "============================================"
echo "LOAD TEST RESULTS"
echo "============================================"
echo ""
echo "HPA Status:"
kubectl get hpa -n $NAMESPACE
echo ""
echo "All Pods:"
kubectl get pods -n $NAMESPACE
echo ""
echo "Resource Usage:"
kubectl top pods -n $NAMESPACE || echo "Metrics server may not be available"
echo ""
echo "Load testing completed!"
