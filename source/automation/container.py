from pathlib import Path

import redis.asyncio as async_redis
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from .notifier import Telegram
from .providers.blofin import BlofinClient
from .repository import AutomationRepository, WSUserStateRepository
from .service import AutomationService

DATABASE_PATH = Path(__file__).resolve().parents[2] / "sqlite.db"
engine = create_async_engine(f"sqlite+aiosqlite:///{DATABASE_PATH.as_posix()}", echo=False)
SessionLocal = async_sessionmaker(bind=engine)

redis_client = async_redis.Redis(decode_responses=True, socket_connect_timeout=1, socket_timeout=1)

ws_repository = WSUserStateRepository(redis_client, SessionLocal)

blofin_client: BlofinClient = BlofinClient(base_url="https://demo-trading-openapi.blofin.com", ws_url="wss://demo-trading-openapi.blofin.com/ws/public")

automation_repository: AutomationRepository = AutomationRepository(redis_client, SessionLocal, blofin_client)
notifier_client: Telegram = Telegram(automation_repository)
automation_service: AutomationService = AutomationService(automation_repository, blofin_client, notifier_client)
