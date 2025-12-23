"""SQLAlchemy models for price alerts."""

from datetime import datetime
from sqlalchemy import BigInteger, String, Float, Boolean, DateTime, Enum as SQLEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
import enum


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class AlertCondition(enum.Enum):
    """Alert trigger condition."""
    ABOVE = "above"
    BELOW = "below"


class Alert(Base):
    """Price alert model."""
    
    __tablename__ = "alerts"
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True, nullable=False)
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    
    # Token info
    token_id: Mapped[str] = mapped_column(String(100), nullable=False)  # CoinGecko ID
    token_symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    token_name: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Alert condition
    condition: Mapped[AlertCondition] = mapped_column(
        SQLEnum(AlertCondition), 
        nullable=False
    )
    target_price: Mapped[float] = mapped_column(Float, nullable=False)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        nullable=False
    )
    triggered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_notified_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    def __repr__(self) -> str:
        return (
            f"<Alert(id={self.id}, user={self.user_id}, "
            f"token={self.token_symbol}, {self.condition.value} ${self.target_price})>"
        )
