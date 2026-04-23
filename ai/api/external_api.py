# api/external_api.py

class ExternalInventoryAPI:
    def analyze_inventory(self, analysis_scope: str, candidate_cells: list[str]) -> dict:
        """
        현재는 테스트용 더미 응답 반환.
        나중에 requests 등을 사용해서 실제 기업 API 호출로 교체 예정.
        """
        return {
            "event_type": "replenishment",
            "cell_id": "CELL-01",
            "items": [
                {
                    "sku_id": "SKU-001",
                    "before": 3,
                    "after": 5,
                    "delta": 2,
                }
            ],
            "expiration_info": {
                "existing_front": "2026-05-10",
                "new_front": "2026-05-05",
            },
        }