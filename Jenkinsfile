pipeline {
    agent any

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Deploy Backend') {
            when {
                changeset "backend/**"
            }
            steps {
                sh '''
                    cd /home/ubuntu/app
                    docker compose up -d --build backend
                '''
            }
        }

        stage('Deploy Frontend') {
            when {
                changeset "frontend/**"
            }
            steps {
                sh '''
                    cp -r ${WORKSPACE}/frontend/* /home/ubuntu/app/frontend/
                    docker compose -f /home/ubuntu/app/docker-compose.yml restart nginx
                '''
            }
        }
    }

    post {
        success {
            echo '✅ 배포 성공!'
        }
        failure {
            echo '❌ 배포 실패!'
        }
    }
}