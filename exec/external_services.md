# 외부 서비스 가입·연동 정보

> 본 프로젝트가 의존하는 외부 서비스 — 가입·키 발급·연동 절차.

## 1. AWS S3 — 스캔 이미지 저장

### 1-1. 가입·버킷 생성
1. https://aws.amazon.com 계정 가입
2. IAM 콘솔 → 사용자 생성 (Programmatic access)
3. 정책 부여: `AmazonS3FullAccess` (또는 본 버킷만 허용하는 custom policy)
4. Access Key ID + Secret Access Key 발급
5. S3 콘솔 → 버킷 생성
   - 리전: `ap-northeast-2` (서울)
   - 이름 예: `aura-scan-images`
   - 차단 설정: 기본 (퍼블릭 차단)

### 1-2. `.env` 반영
```dotenv
AWS_ACCESS_KEY_ID=<발급된 키>
AWS_SECRET_ACCESS_KEY=<발급된 시크릿>
AWS_S3_BUCKET_NAME=aura-scan-images
AWS_REGION=ap-northeast-2
```

### 1-3. 객체 경로 규칙
```
scan-images/{scan_id}/section{section_id}/frame{frame_id}_<uuid>.jpg
```

FE는 presigned URL로만 접근 (BE의 `GET /events/{event_id}/snapshots`가 url 발급).

## 2. AWS EC2 — 운영 호스트

### 2-1. 인스턴스 생성
- AMI: Ubuntu Server 22.04 LTS
- 타입: t3.medium 이상 권장 (docker 9 서비스 동시 실행)
- 스토리지: 30GB+ (DB 데이터, 도커 이미지)
- 키 페어: SSH 접속용 .pem 발급
- 보안그룹: [`porting_manual.md` §4-3](porting_manual.md) 참조

### 2-2. Elastic IP 또는 도메인
SSAFY는 `*.p.ssafy.io` 와일드카드 도메인을 학생 EC2에 매핑해줌:
- `k14s302.p.ssafy.io` → EC2 public IP

### 2-3. SSH 접속
```bash
ssh -i ~/.ssh/<key>.pem ubuntu@k14s302.p.ssafy.io
```

## 3. SSAFY GitLab — 소스 저장소

### 3-1. 접속
- URL: https://lab.ssafy.com/s14-final/S14P31S302
- 로그인: SSAFY 계정 SSO

### 3-2. CI/CD
- Jenkins 자체 호스팅 (EC2 안 컨테이너)
- GitLab webhook → Jenkins `BUILD_TRIGGER_TOKEN` (선택)
- 또는 Jenkins SCM polling (분 단위)

## 4. 외부 SSS (Section Scan Server, 기업 제공)

### 4-1. 서비스 정보
- 호스트: `paymentinapp.iptime.org:9000`
- 프로토콜: HTTP POST + multipart/form-data
- 엔드포인트:
  - `POST /analyze/overview` — overview 촬영 이미지 분석
  - `POST /analyze/retry` — 특정 item_id 재촬영 분석
- 응답: `AnalysisResponse` JSON ([docs](../docs/api/sss/external_api.md))

### 4-2. 가입·인증
- 외부 기업 제공. 별도 가입 없음 (내부 협의로 사용).
- 현재는 인증 없음. 향후 API key 도입 시 `SSS_BASE_URL`과 같은 layer에서 처리.

### 4-3. `.env` 반영
```dotenv
# 기본값(코드 하드코딩): http://paymentinapp.iptime.org:9000
# 변경 시에만:
# SSS_BASE_URL=http://paymentinapp.iptime.org:9000
```

> SSS는 외부 서버라 가용성 보장 X. 다운 시 시연용 mock 분기 — [`docs/plan/z_motor_temp_clamp.md`](../docs/plan/z_motor_temp_clamp.md) §4단계.

## 5. Let's Encrypt — TLS 인증서

### 5-1. certbot 설치
```bash
sudo apt install -y certbot
```

### 5-2. 인증서 발급
```bash
sudo certbot certonly --standalone -d k14s302.p.ssafy.io
# 또는 nginx 가동 중이면 webroot
sudo certbot certonly --webroot -w /var/www/certbot -d k14s302.p.ssafy.io
```

### 5-3. nginx volume mount
`docker-compose.yml`의 nginx 서비스에 `/etc/letsencrypt`를 volume으로 마운트.

### 5-4. 자동 갱신
```bash
sudo crontab -e
# 0 3 * * * certbot renew --quiet --deploy-hook "docker exec nginx nginx -s reload"
```

## 6. Mattermost — CI 알림 (선택)

### 6-1. webhook 발급
- SSAFY Mattermost 워크스페이스
- 채널 설정 → Incoming Webhook 생성
- webhook URL 발급 (예: `https://meeting.ssafy.com/hooks/xxx`)

### 6-2. Jenkins credentials 등록
- Jenkins UI > Credentials > Add
- Kind: Secret text
- ID: `mattermost-webhook`
- Secret: 발급된 webhook URL

### 6-3. Jenkinsfile 사용
```groovy
mattermostSend(
    color: 'good',
    message: "✅ 배포 성공\n..."
)
```

## 7. 외부 카메라 + Jetson (온프레미스)

### 7-1. AI 카메라
- 고정 카메라 (현장 천장 설치)
- AI 서버가 영상 수신 → `POST /event/access` DCA 호출
- 본 프로젝트 외 별도 시스템 (Jetson + ROS 2)

### 7-2. Jetson 플로터
- Jetson Orin 모듈 + ROS 2 Humble
- `onpremise/embedded/plotter_ws/` 참조
- MQTT로 DCA와 통신 (`plotter/cmd` 구독, `plotter/res`·`plotter/state` 발행)
- 모터 제어: CoreXY + Z 서보

## 8. 외부 서비스 요약 — `.env` 필수값 체크리스트

```dotenv
# AWS S3 (이미지)
AWS_ACCESS_KEY_ID=...        # IAM 발급
AWS_SECRET_ACCESS_KEY=...    # IAM 발급
AWS_S3_BUCKET_NAME=...       # S3 콘솔에서 생성한 버킷명
AWS_REGION=ap-northeast-2

# JWT 시크릿 (BE)
JWT_SECRET=...               # 직접 생성: openssl rand -hex 32

# DB 비밀번호
MYSQL_ROOT_PASSWORD=...
MYSQL_PASSWORD=...
MONGO_INITDB_ROOT_PASSWORD=...

# MQTT 인증 (mosquitto.conf의 allow_anonymous=true이지만 클라이언트가 보냄)
MQTT_USERNAME=s302
MQTT_PASSWORD=1
```

위 값들이 누락되거나 잘못되면 다음 증상:
- AWS S3 미설정 → 이미지 업로드 실패, `image_assets` row 적재되지만 presigned URL 발급 시 401
- JWT_SECRET 미설정 → 로그인 토큰 생성/검증 실패
- DB 비밀번호 미일치 → 컨테이너 부팅 실패 (logs에 auth fail)
