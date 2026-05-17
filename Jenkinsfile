pipeline {
    agent any

    environment {
        MM_WEBHOOK       = credentials('mattermost-webhook')
        MYSQL_USER       = credentials('mysql-user')
        MYSQL_PASSWORD   = credentials('mysql-password')
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    env.GIT_COMMIT_MSG = sh(
                        script: 'git log -1 --pretty=%s',
                        returnStdout: true
                    ).trim().take(50)
                }
            }
            post {
                failure {
                    script { env.FAILED_STAGE = 'Checkout' }
                }
            }
        }

        stage('Setup MySQL User') {
            steps {
                sh '''
                    ROOT_PASS=$(grep '^MYSQL_ROOT_PASSWORD=' /home/ubuntu/app/.env | cut -d'=' -f2-)
                    docker exec mysql mysql -u root -p"${ROOT_PASS}" -e "
                    CREATE USER IF NOT EXISTS '${MYSQL_USER}'@'%' IDENTIFIED BY '${MYSQL_PASSWORD}';
                    GRANT ALL PRIVILEGES ON aura.* TO '${MYSQL_USER}'@'%';
                    FLUSH PRIVILEGES;
                    " 2>/dev/null || true
                '''
            }
            post {
                failure {
                    script { env.FAILED_STAGE = 'Setup MySQL User' }
                }
            }
        }

        stage('Deploy Backend') {
            when {
                changeset "backend/**"
            }
            steps {
                sh 'docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build backend'
                script { env.DEPLOYED_BACKEND = 'Backend ✅' }
            }
            post {
                failure {
                    script { env.FAILED_STAGE = 'Deploy Backend' }
                }
            }
        }

        stage('Deploy Device Control') {
            when {
                changeset "onpremise/embedded/device_control_api/**"
            }
            steps {
                sh 'docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build device_control'
                script { env.DEPLOYED_DEVICE_CONTROL = 'Device Control ✅' }
            }
            post {
                failure {
                    script { env.FAILED_STAGE = 'Deploy Device Control' }
                }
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

                    docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build nginx
                '''
                script { env.DEPLOYED_FRONTEND = 'Frontend ✅' }
            }
            post {
                failure {
                    script { env.FAILED_STAGE = 'Deploy Frontend' }
                }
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
                script { env.DEPLOYED_INFRA = 'Infra ✅' }
            }
            post {
                failure {
                    script { env.FAILED_STAGE = 'Reload Infra' }
                }
            }
        }
    }

    post {
        success {
            script {
                def deployed = [env.DEPLOYED_BACKEND, env.DEPLOYED_DEVICE_CONTROL, env.DEPLOYED_FRONTEND, env.DEPLOYED_INFRA]
                    .findAll { it }
                    .join(' | ')
                if (!deployed) deployed = '없음 (수동 트리거)'
                def commitShort = env.GIT_COMMIT?.take(7) ?: 'unknown'
                def commitMsg   = env.GIT_COMMIT_MSG ?: ''
                mattermostSend(
                    color: 'good',
                    message: "✅ 배포 성공\n브랜치: ${env.GIT_BRANCH}\n커밋: ${commitShort} — ${commitMsg}\n빌드: #${env.BUILD_NUMBER}\n배포: ${deployed}"
                )
            }
        }
        failure {
            script {
                def commitShort  = env.GIT_COMMIT?.take(7) ?: 'unknown'
                def commitMsg    = env.GIT_COMMIT_MSG ?: ''
                def failedStage  = env.FAILED_STAGE ?: '알 수 없음'
                mattermostSend(
                    color: 'danger',
                    message: "❌ 배포 실패\n브랜치: ${env.GIT_BRANCH}\n커밋: ${commitShort} — ${commitMsg}\n빌드: #${env.BUILD_NUMBER}\n실패: ${failedStage} ❌"
                )
            }
        }
    }
}
