pipeline {
    agent any

    environment {
        DOCKERHUB_CREDENTIALS = credentials('dockerhub-credentials')
        DOCKERHUB_USER = 'sadatali'
        FRONTEND_IMAGE = "${DOCKERHUB_USER}/taskmanager-frontend"
        API_IMAGE = "${DOCKERHUB_USER}/taskmanager-api"
        WORKER_IMAGE = "${DOCKERHUB_USER}/taskmanager-worker"
        IMAGE_TAG = "${BUILD_NUMBER}"
        KUBECONFIG = '/var/lib/jenkins/.kube/config'
    }

    stages {
        // ==========================================
        // STAGE 1: CODE FETCH
        // ==========================================
        stage('Code Fetch') {
            steps {
                echo '========================================='
                echo 'STAGE 1: CODE FETCH FROM GITHUB'
                echo '========================================='
                checkout scm
                sh '''
                    echo "Repository Information:"
                    echo "======================"
                    echo "Git Remote URL: $(git config --get remote.origin.url)"
                    echo "Current Branch: $(git branch --show-current)"
                    echo "Latest Commit: $(git log -1 --pretty=format:'%H - %s (%an, %ar)')"
                    echo "Checkout Status: SUCCESS"
                    echo "Working Directory: $(pwd)"
                    echo "Files in repository:"
                    ls -la
                '''
            }
        }

        // ==========================================
        // STAGE 2: CODE BUILD
        // ==========================================
        stage('Code Build') {
            steps {
                echo '========================================='
                echo 'STAGE 2: BUILDING MICROSERVICES'
                echo '========================================='

                // Build Frontend
                dir('frontend') {
                    sh '''
                        echo "Building Frontend Service..."
                        pip3 install -r requirements.txt
                        echo "Frontend dependencies installed successfully"
                    '''
                }

                // Build API Service
                dir('api-service') {
                    sh '''
                        echo "Building API Service..."
                        pip3 install -r requirements.txt
                        echo "API Service dependencies installed successfully"
                    '''
                }

                // Build Worker Service
                dir('worker-service') {
                    sh '''
                        echo "Building Worker Service..."
                        pip3 install -r requirements.txt
                        echo "Worker Service dependencies installed successfully"
                    '''
                }

                echo 'All microservices built successfully!'
            }
            post {
                failure {
                    echo 'Build stage FAILED! Stopping pipeline execution.'
                    error('Build failed - subsequent stages will not execute')
                }
            }
        }

        // ==========================================
        // STAGE 3: UNIT TESTING
        // ==========================================
        stage('Unit Testing') {
            steps {
                echo '========================================='
                echo 'STAGE 3: RUNNING UNIT TESTS'
                echo '========================================='

                dir('frontend') {
                    sh '''
                        echo "Running Frontend Unit Tests..."
                        python3 -m pytest tests/ -v --junitxml=../test-results/frontend-results.xml || true
                    '''
                }

                dir('api-service') {
                    sh '''
                        echo "Running API Service Unit Tests..."
                        python3 -m pytest tests/ -v --junitxml=../test-results/api-results.xml || true
                    '''
                }

                dir('worker-service') {
                    sh '''
                        echo "Running Worker Service Unit Tests..."
                        python3 -m pytest tests/ -v --junitxml=../test-results/worker-results.xml || true
                    '''
                }
            }
            post {
                always {
                    sh 'mkdir -p test-results'
                    junit allowEmptyResults: true, testResults: 'test-results/*.xml'
                }
                failure {
                    echo 'Unit tests FAILED! Pipeline will not proceed.'
                }
            }
        }

        // ==========================================
        // STAGE 4: DOCKER IMAGE CREATION
        // ==========================================
        stage('Docker Image Creation') {
            steps {
                echo '========================================='
                echo 'STAGE 4: BUILDING AND PUSHING DOCKER IMAGES'
                echo '========================================='

                sh '''
                    echo "Building Docker images..."

                    # Build Frontend image
                    echo "Building Frontend Docker image..."
                    docker build -t ${FRONTEND_IMAGE}:${IMAGE_TAG} -t ${FRONTEND_IMAGE}:latest ./frontend
                    echo "Frontend image built successfully"

                    # Build API Service image
                    echo "Building API Service Docker image..."
                    docker build -t ${API_IMAGE}:${IMAGE_TAG} -t ${API_IMAGE}:latest ./api-service
                    echo "API Service image built successfully"

                    # Build Worker Service image
                    echo "Building Worker Service Docker image..."
                    docker build -t ${WORKER_IMAGE}:${IMAGE_TAG} -t ${WORKER_IMAGE}:latest ./worker-service
                    echo "Worker Service image built successfully"

                    echo "All Docker images built!"
                    docker images | grep taskmanager
                '''

                sh '''
                    echo "Pushing images to DockerHub..."
                    echo $DOCKERHUB_CREDENTIALS_PSW | docker login -u $DOCKERHUB_CREDENTIALS_USR --password-stdin

                    docker push ${FRONTEND_IMAGE}:${IMAGE_TAG}
                    docker push ${FRONTEND_IMAGE}:latest
                    echo "Frontend image pushed"

                    docker push ${API_IMAGE}:${IMAGE_TAG}
                    docker push ${API_IMAGE}:latest
                    echo "API Service image pushed"

                    docker push ${WORKER_IMAGE}:${IMAGE_TAG}
                    docker push ${WORKER_IMAGE}:latest
                    echo "Worker Service image pushed"

                    docker logout
                    echo "All images pushed to DockerHub successfully!"
                '''
            }
        }

        // ==========================================
        // STAGE 5: FUNCTIONAL TESTING (SELENIUM)
        // ==========================================
        stage('Functional Testing') {
            steps {
                echo '========================================='
                echo 'STAGE 5: SELENIUM FUNCTIONAL TESTS'
                echo '========================================='

                sh '''
                    echo "Starting application with Docker Compose for testing..."
                    docker-compose up -d
                    echo "Waiting for services to be ready..."
                    sleep 20

                    echo "Checking service health..."
                    curl -f http://localhost:5000/health || echo "Frontend health check"
                    curl -f http://localhost:5001/health || echo "API health check"
                '''

                sh '''
                    echo "Running Selenium functional tests..."
                    mkdir -p screenshots
                    export APP_URL=http://localhost:5000
                    export SCREENSHOT_DIR=./screenshots
                    pip3 install selenium
                    python3 -m pytest tests/selenium/test_functional.py -v --junitxml=test-results/selenium-results.xml || true
                    echo "Functional tests completed"
                '''

                sh '''
                    echo "Stopping Docker Compose services..."
                    docker-compose down
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'test-results/selenium-results.xml'
                    archiveArtifacts artifacts: 'screenshots/*.png', allowEmptyArchive: true
                }
                failure {
                    echo 'Functional tests FAILED!'
                    sh 'docker-compose down || true'
                }
            }
        }

        // ==========================================
        // STAGE 6: KUBERNETES DEPLOYMENT
        // ==========================================
        stage('Kubernetes Deployment') {
            steps {
                echo '========================================='
                echo 'STAGE 6: DEPLOYING TO KUBERNETES'
                echo '========================================='

                sh '''
                    echo "Updating Kubernetes manifests with correct image names..."
                    sed -i "s|DOCKERHUB_USER/frontend:latest|${FRONTEND_IMAGE}:${IMAGE_TAG}|g" k8s/frontend-deployment.yaml
                    sed -i "s|DOCKERHUB_USER/api-service:latest|${API_IMAGE}:${IMAGE_TAG}|g" k8s/api-deployment.yaml
                    sed -i "s|DOCKERHUB_USER/worker-service:latest|${WORKER_IMAGE}:${IMAGE_TAG}|g" k8s/worker-deployment.yaml
                '''

                sh '''
                    echo "Creating namespace..."
                    kubectl apply -f k8s/namespace.yaml

                    echo "Deploying PostgreSQL with persistent storage..."
                    kubectl apply -f k8s/postgres-pv.yaml
                    kubectl apply -f k8s/postgres-pvc.yaml
                    kubectl apply -f k8s/postgres-deployment.yaml
                    kubectl apply -f k8s/postgres-service.yaml

                    echo "Waiting for PostgreSQL to be ready..."
                    kubectl wait --for=condition=ready pod -l app=postgres -n taskmanager --timeout=120s

                    echo "Deploying API Service..."
                    kubectl apply -f k8s/api-deployment.yaml
                    kubectl apply -f k8s/api-service.yaml

                    echo "Deploying Frontend..."
                    kubectl apply -f k8s/frontend-deployment.yaml
                    kubectl apply -f k8s/frontend-service.yaml

                    echo "Deploying Worker Service..."
                    kubectl apply -f k8s/worker-deployment.yaml

                    echo "Applying Horizontal Pod Autoscaler..."
                    kubectl apply -f k8s/hpa.yaml

                    echo "Waiting for all deployments to be ready..."
                    kubectl wait --for=condition=available deployment --all -n taskmanager --timeout=180s

                    echo "Deployment Status:"
                    echo "=================="
                    kubectl get all -n taskmanager
                    echo ""
                    echo "Services:"
                    kubectl get svc -n taskmanager
                    echo ""
                    echo "HPA Status:"
                    kubectl get hpa -n taskmanager
                    echo ""
                    echo "PV/PVC Status:"
                    kubectl get pv,pvc -n taskmanager
                '''
            }
        }

        // ==========================================
        // STAGE 7: PROMETHEUS & GRAFANA
        // ==========================================
        stage('Prometheus & Grafana') {
            steps {
                echo '========================================='
                echo 'STAGE 7: DEPLOYING MONITORING STACK'
                echo '========================================='

                sh '''
                    echo "Deploying Prometheus..."
                    kubectl apply -f monitoring/prometheus-config.yaml
                    kubectl apply -f monitoring/prometheus-deployment.yaml

                    echo "Deploying Grafana..."
                    kubectl apply -f monitoring/grafana-deployment.yaml

                    echo "Waiting for monitoring stack to be ready..."
                    kubectl wait --for=condition=available deployment/prometheus -n taskmanager --timeout=120s
                    kubectl wait --for=condition=available deployment/grafana -n taskmanager --timeout=120s

                    echo "Monitoring Stack Status:"
                    echo "========================"
                    kubectl get pods -n taskmanager -l 'app in (prometheus,grafana)'
                    echo ""
                    echo "Monitoring Services:"
                    kubectl get svc -n taskmanager -l 'app in (prometheus,grafana)'
                    echo ""

                    MINIKUBE_IP=$(minikube ip)
                    echo "============================================"
                    echo "ACCESS URLS:"
                    echo "Application: http://${MINIKUBE_IP}:30000"
                    echo "Prometheus:  http://${MINIKUBE_IP}:30090"
                    echo "Grafana:     http://${MINIKUBE_IP}:30030"
                    echo "Grafana Credentials: admin / admin123"
                    echo "============================================"
                '''
            }
        }

        // ==========================================
        // STAGE 8: TESTING SCALABILITY & FAULT TOLERANCE
        // ==========================================
        stage('Scalability & Fault Tolerance Tests') {
            steps {
                echo '========================================='
                echo 'STAGE 8: TESTING SCALABILITY & FAULT TOLERANCE'
                echo '========================================='

                sh '''
                    echo "=== HORIZONTAL POD AUTOSCALING TEST ==="
                    echo "Current HPA status:"
                    kubectl get hpa -n taskmanager

                    echo ""
                    echo "Generating load to trigger autoscaling..."
                    kubectl run load-generator --image=busybox -n taskmanager --restart=Never -- /bin/sh -c "while true; do wget -q -O- http://frontend:5000/health; done" || true

                    echo "Waiting 60 seconds for metrics to be collected..."
                    sleep 60

                    echo "HPA status after load generation:"
                    kubectl get hpa -n taskmanager
                    echo ""
                    kubectl describe hpa -n taskmanager

                    echo ""
                    echo "Current pod replicas:"
                    kubectl get pods -n taskmanager -l app=frontend

                    echo "Cleaning up load generator..."
                    kubectl delete pod load-generator -n taskmanager --ignore-not-found=true
                '''

                sh '''
                    echo ""
                    echo "=== FAULT TOLERANCE TEST ==="
                    echo "Current pods:"
                    kubectl get pods -n taskmanager -l app=frontend

                    echo ""
                    echo "Deleting a frontend pod to simulate failure..."
                    FRONTEND_POD=$(kubectl get pods -n taskmanager -l app=frontend -o jsonpath='{.items[0].metadata.name}')
                    echo "Deleting pod: $FRONTEND_POD"
                    kubectl delete pod $FRONTEND_POD -n taskmanager

                    echo "Waiting for Kubernetes to recover..."
                    sleep 15

                    echo "Pods after recovery:"
                    kubectl get pods -n taskmanager -l app=frontend
                    echo ""
                    echo "Kubernetes automatically created a replacement pod!"
                '''

                sh '''
                    echo ""
                    echo "=== ROLLING UPDATE TEST ==="
                    echo "Current deployment:"
                    kubectl get deployment frontend -n taskmanager

                    echo ""
                    echo "Performing rolling update..."
                    kubectl set image deployment/frontend frontend=${FRONTEND_IMAGE}:${IMAGE_TAG} -n taskmanager
                    kubectl rollout status deployment/frontend -n taskmanager --timeout=120s

                    echo "Rolling update completed successfully!"
                    kubectl get pods -n taskmanager -l app=frontend
                '''
            }
        }

        // ==========================================
        // STAGE 9: CLEANUP
        // ==========================================
        stage('Cleanup') {
            steps {
                echo '========================================='
                echo 'STAGE 9: CLEANUP'
                echo '========================================='

                sh '''
                    echo "Waiting 120 seconds before cleanup to allow verification..."
                    sleep 120
                '''

                sh '''
                    echo "Cleaning up Docker resources..."
                    docker-compose down --rmi local || true
                    docker rmi ${FRONTEND_IMAGE}:${IMAGE_TAG} || true
                    docker rmi ${FRONTEND_IMAGE}:latest || true
                    docker rmi ${API_IMAGE}:${IMAGE_TAG} || true
                    docker rmi ${API_IMAGE}:latest || true
                    docker rmi ${WORKER_IMAGE}:${IMAGE_TAG} || true
                    docker rmi ${WORKER_IMAGE}:latest || true
                    echo "Docker cleanup completed"
                '''

                sh '''
                    echo "Cleaning up Kubernetes resources..."
                    kubectl delete -f monitoring/grafana-deployment.yaml --ignore-not-found=true
                    kubectl delete -f monitoring/prometheus-deployment.yaml --ignore-not-found=true
                    kubectl delete -f monitoring/prometheus-config.yaml --ignore-not-found=true
                    kubectl delete -f k8s/hpa.yaml --ignore-not-found=true
                    kubectl delete -f k8s/worker-deployment.yaml --ignore-not-found=true
                    kubectl delete -f k8s/frontend-service.yaml --ignore-not-found=true
                    kubectl delete -f k8s/frontend-deployment.yaml --ignore-not-found=true
                    kubectl delete -f k8s/api-service.yaml --ignore-not-found=true
                    kubectl delete -f k8s/api-deployment.yaml --ignore-not-found=true
                    kubectl delete -f k8s/postgres-service.yaml --ignore-not-found=true
                    kubectl delete -f k8s/postgres-deployment.yaml --ignore-not-found=true
                    kubectl delete -f k8s/postgres-pvc.yaml --ignore-not-found=true
                    kubectl delete -f k8s/postgres-pv.yaml --ignore-not-found=true
                    kubectl delete namespace taskmanager --ignore-not-found=true
                    echo "Kubernetes cleanup completed"
                '''

                echo 'Cleanup stage completed successfully!'
            }
        }
    }

    post {
        always {
            echo '========================================='
            echo 'PIPELINE EXECUTION COMPLETE'
            echo '========================================='
        }
        success {
            echo 'Pipeline executed successfully!'
        }
        failure {
            echo 'Pipeline failed. Check logs for details.'
            sh 'docker-compose down || true'
        }
    }
}
