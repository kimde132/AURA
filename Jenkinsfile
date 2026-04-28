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
            mattermostSend(
                color: 'good',
                message: """✅ 배포 성공
- 브랜치: ${env.GIT_BRANCH}
- 커밋: ${env.GIT_COMMIT?.take(7)}
- 빌드: [#${env.BUILD_NUMBER}](${env.BUILD_URL})""",
                endpoint: "${MM_WEBHOOK}",
                channel: 'S302-CI/CD'
            )
        }
        failure {
            mattermostSend(
                color: 'danger',
                message: """❌ 배포 실패
- 브랜치: ${env.GIT_BRANCH}
- 커밋: ${env.GIT_COMMIT?.take(7)}
- 빌드: [#${env.BUILD_NUMBER}](${env.BUILD_URL})
- 로그 확인 필요""",
                endpoint: "${MM_WEBHOOK}",
                channel: 'S302-CI/CD'
            )
        }
    }
}
