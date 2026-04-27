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
                // docker-compose.yml 이 리포 루트에 있으므로 workspace 기준으로 빌드.
                // build context (./backend) 는 ${WORKSPACE}/backend 로 자연스럽게 해석된다.
                sh 'docker compose -f ${WORKSPACE}/docker-compose.yml up -d --build backend'
            }
        }

        stage('Deploy Frontend') {
            when {
                changeset "frontend/**"
            }
            steps {
                // ⚠️ 현재는 Vite 빌드 산출물(dist/)이 아닌 소스를 그대로 떨군다.
                //    프론트가 빌드 단계 도입하면 cp 대상 경로를 dist/ 로 바꿔야 함.
                sh '''
                    cp -r ${WORKSPACE}/frontend/* /home/ubuntu/app/frontend/
                    docker compose -f ${WORKSPACE}/docker-compose.yml restart nginx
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