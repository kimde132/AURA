"""알림 스케줄러.

APScheduler AsyncIOScheduler 기반.
site별 timezone 기준 매일 자정 실행.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler

scheduler = AsyncIOScheduler()
