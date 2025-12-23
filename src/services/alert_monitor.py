"""Alert monitoring service - background price checker."""

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from aiogram import Bot

from ..database.models import AlertCondition
from ..database.repository import AlertRepository
from ..config import get_settings
from .price_fetcher import price_fetcher

if TYPE_CHECKING:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler

logger = logging.getLogger(__name__)
settings = get_settings()


class AlertMonitor:
    """Monitors prices and triggers alerts."""
    
    def __init__(self, bot: Bot):
        self.bot = bot
        self._scheduler: "AsyncIOScheduler | None" = None
    
    async def start(self, scheduler: "AsyncIOScheduler") -> None:
        """Start the alert monitoring job."""
        self._scheduler = scheduler
        scheduler.add_job(
            self.check_alerts,
            "interval",
            seconds=settings.check_interval,
            id="alert_checker",
            replace_existing=True,
            max_instances=1
        )
        logger.info(f"Alert monitor started (interval: {settings.check_interval}s)")
    
    async def stop(self) -> None:
        """Stop the alert monitoring."""
        if self._scheduler:
            self._scheduler.remove_job("alert_checker")
        await price_fetcher.close()
        logger.info("Alert monitor stopped")
    
    async def check_alerts(self) -> None:
        """Check all active alerts against current prices."""
        try:
            # Get all unique tokens being monitored
            token_ids = await AlertRepository.get_unique_tokens()
            if not token_ids:
                return
            
            # Fetch all prices in one batch request
            prices = await price_fetcher.get_prices_bulk(token_ids)
            if not prices:
                logger.warning("Failed to fetch any prices")
                return
            
            # Get all active alerts
            alerts = await AlertRepository.get_all_active_alerts()
            
            # Check each alert
            for alert in alerts:
                current_price = prices.get(alert.token_id)
                if current_price is None:
                    continue
                
                triggered = self._check_condition(
                    current_price, 
                    alert.target_price, 
                    alert.condition
                )
                
                if triggered:
                    await self._handle_triggered_alert(alert, current_price)
        
        except Exception as e:
            logger.error(f"Error checking alerts: {e}", exc_info=True)
    
    def _check_condition(
        self, 
        current: float, 
        target: float, 
        condition: AlertCondition
    ) -> bool:
        """Check if price condition is met."""
        if condition == AlertCondition.ABOVE:
            return current >= target
        else:  # BELOW
            return current <= target
    
    async def _handle_triggered_alert(self, alert, current_price: float) -> None:
        """Handle a triggered alert - send notification."""
        try:
            # Check cooldown
            should_notify = await AlertRepository.should_notify(
                alert, 
                settings.alert_cooldown_minutes
            )
            if not should_notify:
                return
            
            # Format message
            emoji = "🚀" if alert.condition == AlertCondition.ABOVE else "📉"
            condition_text = "выше" if alert.condition == AlertCondition.ABOVE else "ниже"
            
            message = (
                f"{emoji} <b>Алерт сработал!</b>\n\n"
                f"<b>{alert.token_name}</b> ({alert.token_symbol})\n"
                f"Текущая цена: <code>${current_price:,.4f}</code>\n"
                f"Условие: {condition_text} <code>${alert.target_price:,.4f}</code>\n\n"
                f"⏰ {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC\n\n"
                f'<a href="https://www.coingecko.com">Data provided by CoinGecko</a>'
            )
            
            # Send notification
            await self.bot.send_message(
                chat_id=alert.chat_id,
                text=message,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
            
            # Update last notified and deactivate
            await AlertRepository.update_last_notified(alert.id)
            await AlertRepository.deactivate(alert.id)
            
            logger.info(f"Alert {alert.id} triggered and sent to user {alert.user_id}")
        
        except Exception as e:
            logger.error(f"Failed to send alert notification: {e}")
