"""계정 유스케이스 서비스."""
from app.domain.account.ports import AccountRepository


class AccountService:
    """로그인/회원가입/권한 검증 등을 담당."""

    def __init__(self, repository: AccountRepository) -> None:
        self._repo = repository

    # TODO: 유스케이스 메서드 정의 예정
