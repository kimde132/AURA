pipeline {
    agent any

    environment {
        MM_WEBHOOK = credentials('mattermost-webhook')
    }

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
                    docker build \
                      --build-arg VITE_USE_MOCK=false \
                      --build-arg VITE_API_BASE_URL=https://k14s302.p.ssafy.io/api/v1 \
                      --build-arg VITE_SOCKET_URL=https://k14s302.p.ssafy.io \
                      -t aura-frontend \
                      ${WORKSPACE}/frontend

                    docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build frontend
                '''
            }
        }

        stage('Reload Infra') {
            when {
                anyOf {
                    changeset "infra/**"
                    changeset "docker-compose.yml"
                    triggeredBy 'UserIdCause'
                }
            }
            steps {
                sh '''
                    mkdir -p /home/ubuntu/app/mosquitto
                    mkdir -p /home/ubuntu/app/nginx
                    mkdir -p /home/ubuntu/app/prometheus
                    mkdir -p /home/ubuntu/app/grafana/provisioning
                    cp ${WORKSPACE}/infra/mosquitto/mosquitto.conf /home/ubuntu/app/mosquitto/mosquitto.conf
                    cp ${WORKSPACE}/infra/nginx/default.conf /home/ubuntu/app/nginx/default.conf
                    cp ${WORKSPACE}/infra/prometheus/prometheus.yml /home/ubuntu/app/prometheus/prometheus.yml
                    cp -r ${WORKSPACE}/infra/grafana/provisioning/. /home/ubuntu/app/grafana/provisioning/
                    docker compose -f ${WORKSPACE}/docker-compose.yml up -d --no-recreate
                '''
            }
        }
    }

    post {
        success {
            mattermostSend(
                color: 'good',
                message: """✅ 배포 성공
- 브랜치: ${env.GIT_BRANCH}
- 커밋: ${env.GIT_COMMIT?.take(7)}
- 빌드: [#${env.BUILD_NUMBER}](${env.BUILD_URL})"""
            )
        }
        failure {
            mattermostSend(
                color: 'danger',
                message: """❌ 배포 실패
- 브랜치: ${env.GIT_BRANCH}
- 커밋: ${env.GIT_COMMIT?.take(7)}
- 빌드: [#${env.BUILD_NUMBER}](${env.BUILD_URL})
- 로그 확인 필요"""
            )
        }
    }
}
