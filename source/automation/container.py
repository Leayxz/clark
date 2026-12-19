import redis.asyncio as async_redis

from pathlib import Path
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from .notifier import Telegram
from .providers.lnmarkets import LNMClient, LNMConfig
from .repository import AutomationRepository, WSRepository
from .service import AutomationService
from ..constants import Exchange

DATABASE_PATH = Path(__file__).resolve().parents[2] / "sqlite.db"
engine = create_async_engine(f"sqlite+aiosqlite:///{DATABASE_PATH.as_posix()}", echo=False)
SessionLocal = async_sessionmaker(bind=engine)

redis_client = async_redis.Redis(decode_responses=True, socket_connect_timeout=1, socket_timeout=1)

ws_lnm_repository = WSRepository(redis_client, SessionLocal, exchange=Exchange.LNMARKETS)

lnm_config = LNMConfig(network="signet")
lnmarkets_client: LNMClient = LNMClient(config=lnm_config)

automation_repository = AutomationRepository(redis_client, SessionLocal, lnmarkets_client)

notifier_client: Telegram = Telegram(automation_repository)

lnmarkets_service: AutomationService = AutomationService(automation_repository, lnmarkets_client, notifier_client, roundtrip_tax=Exchange.LNM_ROUNDTRIP_TAX)
