"""AWS S3 이미지 업로드·presigned URL 서비스."""
from __future__ import annotations

import asyncio

import boto3
from botocore.config import Config

from app.core.config import settings


class S3Service:
    def __init__(self) -> None:
        region = settings.AWS_REGION or "ap-northeast-2"
        self._client = boto3.client(
            "s3",
            region_name=region,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            endpoint_url=f"https://s3.{region}.amazonaws.com",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "virtual"},
            ),
        )
        self._bucket = settings.AWS_S3_BUCKET_NAME

    async def upload_image(
        self, file_bytes: bytes, key: str, content_type: str = "image/jpeg"
    ) -> str:
        """S3에 업로드 후 HTTPS URL을 반환한다."""
        await asyncio.to_thread(
            self._client.put_object,
            Bucket=self._bucket,
            Key=key,
            Body=file_bytes,
            ContentType=content_type,
        )
        return f"https://{self._bucket}.s3.{settings.AWS_REGION}.amazonaws.com/{key}"

    async def generate_presigned_url(self, key: str, expires: int = 3600) -> str:
        """S3 객체에 대한 presigned GET URL을 생성한다."""
        return await asyncio.to_thread(
            self._client.generate_presigned_url,
            "get_object",
            Params={"Bucket": self._bucket, "Key": key},
            ExpiresIn=expires,
        )


_instance: S3Service | None = None


def get_s3_service() -> S3Service:
    """모듈 단위 S3Service 싱글턴. 첫 호출 시 boto3 클라이언트를 초기화한다."""
    global _instance
    if _instance is None:
        _instance = S3Service()
    return _instance
