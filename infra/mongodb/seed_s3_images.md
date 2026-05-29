# S3 시드 이미지 업로드 가이드 (시연용)

`02_data.sql` image_assets 5 row + `init-data.js` inventory_events 5건의 scan_id와 정합한 S3 객체를 업로드하기 위한 절차.

## 1. 이미지 준비 (5장)

### 옵션 A — claude.ai 이미지 생성
claude.ai 채팅에서 다음 프롬프트로 5장 다운로드:

```
의약품 약병 사진, 흰 배경, 라벨이 보이는 정면 각도, 1024x1024px, JPEG
```

각각 라벨 변형:
1. **amoxicillin.jpg** — "Amoxicillin 250mg" 흰 캡슐병
2. **metformin.jpg** — "Metformin 500mg" 정 처방약병
3. **aspirin.jpg** — "Aspirin 500mg" OTC 약병
4. **betadine.jpg** — "Betadine Solution" 갈색 소독액 병
5. **vitamin_c.jpg** — "Vitamin C 1000mg" 비타민 통

### 옵션 B — 무료 이미지
- unsplash.com / pexels.com에서 `pharmacy bottle`, `medicine bottle` 검색
- 라이선스 무료 5장 다운로드, 위 파일명으로 rename

## 2. S3 업로드

### bucket 이름 확인
```bash
sudo grep AWS_S3_BUCKET_NAME /home/ubuntu/app/.env
# 예: AWS_S3_BUCKET_NAME=aura-images-dev
```

### AWS CLI 업로드
```bash
BUCKET=<bucket-name>

aws s3 cp amoxicillin.jpg s3://$BUCKET/scan-images/1716200000001/section1/frame1_seed01.jpg \
  --content-type image/jpeg

aws s3 cp metformin.jpg   s3://$BUCKET/scan-images/1716300000001/section2/frame1_seed02.jpg \
  --content-type image/jpeg

aws s3 cp aspirin.jpg     s3://$BUCKET/scan-images/1716400000001/section4/frame1_seed03.jpg \
  --content-type image/jpeg

aws s3 cp betadine.jpg    s3://$BUCKET/scan-images/1716500000002/section9/frame1_seed05.jpg \
  --content-type image/jpeg

aws s3 cp vitamin_c.jpg   s3://$BUCKET/scan-images/1716600000001/section10/frame1_seed04.jpg \
  --content-type image/jpeg
```

### 검증
```bash
aws s3 ls s3://$BUCKET/scan-images/ --recursive | head -10
# 5 객체 모두 보여야 함
```

## 3. S3 버킷 정책 점검 (한 번)

- **Block all public access**: ON (presigned URL로만 접근)
- **CORS**: FE 도메인 허용 (presigned URL을 FE가 GET하기 위해)

`s3:CorsConfiguration`:
```json
[
    {
        "AllowedOrigins": ["https://your-domain.example.com"],
        "AllowedMethods": ["GET"],
        "AllowedHeaders": ["*"],
        "MaxAgeSeconds": 3000
    }
]
```

- BE 사용 IAM 사용자/Role에 `s3:PutObject` + `s3:GetObject` 권한

## 4. 시드 적용 (MySQL/Mongo 재초기화 동반)

```bash
cd /home/ubuntu/app
sudo docker compose down mysql mongodb
sudo docker volume rm app_mysql_data app_mongodb_data
sudo docker compose up -d mysql mongodb

sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-indexes.js

sudo docker exec -i mongodb mongosh aura --quiet \
  -u admin -p "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin \
  < infra/mongodb/init-data.js

sudo docker compose restart backend device_control
```

## 5. 시연 검증

```bash
TOKEN="<JWT>"

# 1. image_assets row 확인
sudo docker exec -i mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" aura -e \
  "SELECT reference_id, s3_url FROM image_assets WHERE asset_type=\"scan\";"'

# 2. inventory_events에 scan_id 연결된 docs 확인
sudo docker exec mongodb mongosh aura --quiet --eval \
  'db.inventory_events.find({scan_id: {$exists: true}}, {event_id:1, scan_id:1, sku_id:1, _id:0}).pretty()'

# 3. snapshots endpoint 호출 (scan_id 연결된 event 중 1건)
EVENT_ID="evt-0002"   # sku-001 picking, scan_id=1716200000001
curl -H "Authorization: Bearer $TOKEN" \
  https://your-domain.example.com/api/v1/inventory/events/$EVENT_ID/snapshots | jq

# 기대 응답:
# {
#   "data": {
#     "event_id": "evt-0002",
#     "scan_id": "1716200000001",
#     "snapshots": [
#       {
#         "id": "...",
#         "presigned_url": "https://<bucket>.s3.ap-northeast-2.amazonaws.com/scan-images/.../frame1_seed01.jpg?X-Amz-...",
#         "file_size_kb": 85,
#         "captured_at": "..."
#       }
#     ]
#   }
# }
```

브라우저에서 `presigned_url`을 새 탭으로 열면 약병 이미지가 표시되면 성공.

## 매칭표 (참고)

| event_id (init-data.js) | scan_id | S3 key | image_assets row | 약품 |
|---|---|---|---|---|
| evt-0002 | 1716200000001 | scan-images/1716200000001/section1/frame1_seed01.jpg | site-001 / 1716200000001 | 아목시실린 |
| evt-0004 | 1716300000001 | scan-images/1716300000001/section2/frame1_seed02.jpg | site-001 / 1716300000001 | 메트포르민 |
| evt-0007 | 1716400000001 | scan-images/1716400000001/section4/frame1_seed03.jpg | site-001 / 1716400000001 | 아스피린 (FEFO 위반 event) |
| evt-0015 | 1716500000002 | scan-images/1716500000002/section9/frame1_seed05.jpg | site-002 / 1716500000002 | 베타딘 |
| evt-0017 | 1716600000001 | scan-images/1716600000001/section10/frame1_seed04.jpg | site-002 / 1716600000001 | 비타민C |

> evt-NNNN은 init-data.js의 evtNo 인덱스. events 배열 0-base인덱스의 1·3·6·14·16에 scan_id 연결.

## 운영 시 vs 시드 시 차이

| 시점 | 흐름 |
|---|---|
| **운영 시 (실 스캔)** | DCA → BE `/internal/scan/{id}/image` → BE가 S3 PUT + MySQL image_assets row 자동 적재 |
| **시드 시 (시연용)** | 사용자가 직접 S3 객체 PUT + MySQL image_assets row를 `02_data.sql`로 시드 |

시드는 운영 자동 흐름과 정합한 key 패턴을 사용하므로, 운영 시점부터 동일 endpoint로 발급되는 presigned URL이 시드 객체에도 정확히 작동.
