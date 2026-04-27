"""계정 저장소 어댑터 (MySQL 기반 예정)."""
from app.domain.account.ports import AccountRepository


class MySQLAccountRepository(AccountRepository):
    """MySQL로 사용자 정보 영속화."""

    # TODO: ABC 메서드 구현 예정
    pass
