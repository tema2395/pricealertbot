"""Inline keyboards for the bot."""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_alert_keyboard(alert_id: int) -> InlineKeyboardMarkup:
    """Keyboard with delete button for an alert."""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(
            text="🗑 Удалить",
            callback_data=f"delete_alert:{alert_id}"
        )
    )
    return builder.as_markup()


def get_alerts_list_keyboard(alerts: list) -> InlineKeyboardMarkup:
    """Keyboard with all user's alerts for quick management."""
    builder = InlineKeyboardBuilder()
    for alert in alerts[:10]:  # Limit to 10 buttons
        condition = "↑" if alert.condition.value == "above" else "↓"
        builder.add(
            InlineKeyboardButton(
                text=f"🗑 {alert.token_symbol} {condition} ${alert.target_price:,.2f}",
                callback_data=f"delete_alert:{alert.id}"
            )
        )
    builder.adjust(1)  # One button per row
    return builder.as_markup()


def get_search_results_keyboard(results: list) -> InlineKeyboardMarkup:
    """Keyboard with search results for token selection."""
    builder = InlineKeyboardBuilder()
    for result in results[:5]:  # Limit to 5
        rank = f"#{result.market_cap_rank}" if result.market_cap_rank else ""
        builder.add(
            InlineKeyboardButton(
                text=f"{result.symbol} - {result.name} {rank}",
                callback_data=f"select_token:{result.id}"
            )
        )
    builder.adjust(1)
    return builder.as_markup()


def get_condition_keyboard(token_id: str) -> InlineKeyboardMarkup:
    """Keyboard for selecting alert condition."""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(
            text="📈 Выше (Above)",
            callback_data=f"condition:{token_id}:above"
        ),
        InlineKeyboardButton(
            text="📉 Ниже (Below)", 
            callback_data=f"condition:{token_id}:below"
        )
    )
    builder.adjust(1)
    return builder.as_markup()


def get_confirm_keyboard(action: str, item_id: int) -> InlineKeyboardMarkup:
    """Confirmation keyboard."""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="✅ Да", callback_data=f"confirm:{action}:{item_id}"),
        InlineKeyboardButton(text="❌ Нет", callback_data=f"cancel:{action}:{item_id}")
    )
    return builder.as_markup()
