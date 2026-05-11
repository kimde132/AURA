// infra/mongodb/init-replica.js
// MongoDB 컨테이너 최초 생성 시 자동 실행
// Replica Set 초기화 (Change Stream 활성화용)

try {
  rs.status();
  print("Replica Set already initialized");
} catch (e) {
  rs.initiate({
    _id: "rs0",
    members: [{ _id: 0, host: "mongodb:27017" }],
  });
  print("Replica Set initialized: rs0");
}