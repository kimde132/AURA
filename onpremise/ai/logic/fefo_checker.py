# logic/fefo_checker.py
#
# Runtime unused / future domain placeholder:
# The current AI pipeline does not import FEFO checks.

from datetime import date


class FEFORuleChecker:
    def check_replenishment_fefo(
        self,
        existing_front_expiration: date,
        new_front_expiration: date,
    ) -> str:
        """
        보충 상황에서만 사용하는 FEFO 규칙.
        새로 들어온 상품이 앞에 위치하면서
        기존 앞 상품보다 유통기한이 더 짧으면 위반.
        """
        if new_front_expiration < existing_front_expiration:
            return "fefo_violation"

        return "fefo_valid"
