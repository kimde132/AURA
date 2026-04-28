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
                sh 'docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build backend'
            }
        }

        stage('Deploy Frontend') {
            when {
                changeset "frontend/**"
            }
            steps {
                sh '''
                    cp -r ${WORKSPACE}/frontend/* /home/ubuntu/app/frontend/
                    docker compose -f ${WORKSPACE}/docker-compose.yml restart nginx
                '''
            }
        }

        stage('Reload Infra') {
            when {
                anyOf {
                    changeset "infra/**"
                    changeset "docker-compose.yml"
                }
            }
            steps {
                sh '''
                    docker compose -f ${WORKSPACE}/docker-compose.yml up -d --force-recreate nginx mosquitto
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

// test trigger