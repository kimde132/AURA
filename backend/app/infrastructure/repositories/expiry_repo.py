"""유통기한 저장소 어댑터 (MongoDB 기반 예정)."""
from app.domain.expiry.ports import ExpiryRepository


class MongoExpiryRepository(ExpiryRepository):
    """MongoDB로 유통기한 기록 영속화."""

    # TODO: ABC 메서드 구현 예정
    pass
