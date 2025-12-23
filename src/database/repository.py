"""Database repository for CRUD operations."""

from datetime import datetime, timedelta
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from contextlib import asynccontextmanager
from typing import AsyncGenerator
import os

from .models import Base, Alert, AlertCondition
from ..config import get_settings


settings = get_settings()

# Ensure data directory exists
os.makedirs("data", exist_ok=True)

# Create async engine and session factory
engine = create_async_engine(settings.database_url, echo=False)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def init_db() -> None:
    """Initialize database and create tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get database session context manager."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


class AlertRepository:
    """Repository for Alert CRUD operations."""
    
    @staticmethod
    async def create(
        user_id: int,
        chat_id: int,
        token_id: str,
        token_symbol: str,
        token_name: str,
        condition: AlertCondition,
        target_price: float
    ) -> Alert:
        """Create a new alert."""
        async with get_session() as session:
            alert = Alert(
                user_id=user_id,
                chat_id=chat_id,
                token_id=token_id,
                token_symbol=token_symbol.upper(),
                token_name=token_name,
                condition=condition,
                target_price=target_price
            )
            session.add(alert)
            await session.flush()
            await session.refresh(alert)
            return alert
    
    @staticmethod
    async def get_by_id(alert_id: int) -> Alert | None:
        """Get alert by ID."""
        async with get_session() as session:
            result = await session.execute(
                select(Alert).where(Alert.id == alert_id)
            )
            return result.scalar_one_or_none()
    
    @staticmethod
    async def get_user_alerts(user_id: int, active_only: bool = True) -> list[Alert]:
        """Get all alerts for a user."""
        async with get_session() as session:
            query = select(Alert).where(Alert.user_id == user_id)
            if active_only:
                query = query.where(Alert.is_active == True)
            query = query.order_by(Alert.created_at.desc())
            result = await session.execute(query)
            return list(result.scalars().all())
    
    @staticmethod
    async def get_all_active_alerts() -> list[Alert]:
        """Get all active alerts across all users."""
        async with get_session() as session:
            result = await session.execute(
                select(Alert).where(Alert.is_active == True)
            )
            return list(result.scalars().all())
    
    @staticmethod
    async def get_unique_tokens() -> list[str]:
        """Get list of unique token IDs being monitored."""
        async with get_session() as session:
            result = await session.execute(
                select(Alert.token_id).where(Alert.is_active == True).distinct()
            )
            return [row[0] for row in result.all()]
    
    @staticmethod
    async def deactivate(alert_id: int) -> bool:
        """Deactivate an alert."""
        async with get_session() as session:
            result = await session.execute(
                update(Alert)
                .where(Alert.id == alert_id)
                .values(is_active=False, triggered_at=datetime.utcnow())
            )
            return result.rowcount > 0
    
    @staticmethod
    async def delete(alert_id: int, user_id: int) -> bool:
        """Delete an alert (only by owner)."""
        async with get_session() as session:
            result = await session.execute(
                delete(Alert)
                .where(Alert.id == alert_id, Alert.user_id == user_id)
            )
            return result.rowcount > 0
    
    @staticmethod
    async def update_last_notified(alert_id: int) -> None:
        """Update last notification timestamp."""
        async with get_session() as session:
            await session.execute(
                update(Alert)
                .where(Alert.id == alert_id)
                .values(last_notified_at=datetime.utcnow())
            )
    
    @staticmethod
    async def should_notify(alert: Alert, cooldown_minutes: int) -> bool:
        """Check if alert should send notification (respects cooldown)."""
        if alert.last_notified_at is None:
            return True
        cooldown = timedelta(minutes=cooldown_minutes)
        return datetime.utcnow() - alert.last_notified_at > cooldown
    
    @staticmethod
    async def count_user_alerts(user_id: int) -> int:
        """Count active alerts for a user."""
        async with get_session() as session:
            result = await session.execute(
                select(Alert)
                .where(Alert.user_id == user_id, Alert.is_active == True)
            )
            return len(result.scalars().all())
