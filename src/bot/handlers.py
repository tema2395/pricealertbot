"""Telegram bot command handlers."""

import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..database.models import AlertCondition
from ..database.repository import AlertRepository
from ..services.price_fetcher import price_fetcher
from .keyboards import (
    get_alert_keyboard,
    get_alerts_list_keyboard,
    get_search_results_keyboard,
    get_condition_keyboard
)

logger = logging.getLogger(__name__)
router = Router(name="main")

# Maximum alerts per user
MAX_ALERTS_PER_USER = 20


class AlertStates(StatesGroup):
    """FSM states for alert creation."""
    waiting_for_price = State()


# ============== Command Handlers ==============

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Handle /start command."""
    welcome_text = """
🤖 <b>Price Alert Bot</b>

Я помогу отслеживать цены криптовалют и уведомлю, когда они достигнут нужного уровня.

<b>Команды:</b>
/alert <code>&lt;токен&gt; &lt;above|below&gt; &lt;цена&gt;</code>
↳ Создать алерт

/price <code>&lt;токен&gt;</code>
↳ Текущая цена

/search <code>&lt;запрос&gt;</code>
↳ Найти токен

/list
↳ Мои алерты

/delete <code>&lt;id&gt;</code>
↳ Удалить алерт

<b>Примеры:</b>
<code>/alert btc above 100000</code>
<code>/alert eth below 3000</code>
<code>/price sol</code>
"""
    await message.answer(welcome_text, parse_mode="HTML")


@router.message(Command("price"))
async def cmd_price(message: Message) -> None:
    """Handle /price command - get current token price."""
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "❓ Укажите токен\n"
            "Пример: <code>/price btc</code>",
            parse_mode="HTML"
        )
        return
    
    query = args[1].strip()
    await message.answer("🔍 Ищу...")
    
    # Find token
    token = await price_fetcher.validate_token(query)
    if not token:
        await message.answer(
            f"❌ Токен <code>{query}</code> не найден\n"
            "Попробуйте /search для поиска",
            parse_mode="HTML"
        )
        return
    
    # Get detailed info
    info = await price_fetcher.get_token_info(token.id)
    if not info:
        await message.answer("❌ Не удалось получить данные")
        return
    
    # Format price change
    change = info.price_change_24h
    change_emoji = "🟢" if change >= 0 else "🔴"
    change_text = f"+{change:.2f}%" if change >= 0 else f"{change:.2f}%"
    
    await message.answer(
        f"💰 <b>{info.name}</b> ({info.symbol})\n\n"
        f"Цена: <code>${info.current_price:,.4f}</code>\n"
        f"24ч: {change_emoji} {change_text}\n\n"
        f'<a href="https://www.coingecko.com">Data provided by CoinGecko</a>',
        parse_mode="HTML",
        disable_web_page_preview=True
    )


@router.message(Command("search"))
async def cmd_search(message: Message) -> None:
    """Handle /search command - search for tokens."""
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "❓ Укажите запрос\n"
            "Пример: <code>/search ethereum</code>",
            parse_mode="HTML"
        )
        return
    
    query = args[1].strip()
    await message.answer("🔍 Ищу...")
    
    results = await price_fetcher.search_tokens(query)
    if not results:
        await message.answer(f"❌ Ничего не найдено по запросу <code>{query}</code>", parse_mode="HTML")
        return
    
    text = "🔎 <b>Результаты поиска:</b>\n\n"
    for i, r in enumerate(results[:10], 1):
        rank = f" (#{r.market_cap_rank})" if r.market_cap_rank else ""
        text += f"{i}. <b>{r.symbol}</b> - {r.name}{rank}\n"
        text += f"   ID: <code>{r.id}</code>\n"
    
    await message.answer(text, parse_mode="HTML")


@router.message(Command("alert"))
async def cmd_alert(message: Message, state: FSMContext) -> None:
    """Handle /alert command - create price alert."""
    args = message.text.split()
    
    # Parse arguments: /alert <token> <above|below> <price>
    if len(args) < 4:
        await message.answer(
            "❓ <b>Формат:</b>\n"
            "<code>/alert &lt;токен&gt; &lt;above|below&gt; &lt;цена&gt;</code>\n\n"
            "<b>Примеры:</b>\n"
            "<code>/alert btc above 100000</code>\n"
            "<code>/alert eth below 3000</code>",
            parse_mode="HTML"
        )
        return
    
    token_query = args[1]
    condition_str = args[2].lower()
    
    try:
        target_price = float(args[3].replace(",", "").replace("$", ""))
    except ValueError:
        await message.answer("❌ Неверный формат цены")
        return
    
    if target_price <= 0:
        await message.answer("❌ Цена должна быть больше 0")
        return
    
    if condition_str not in ("above", "below"):
        await message.answer(
            "❌ Условие должно быть <code>above</code> или <code>below</code>",
            parse_mode="HTML"
        )
        return
    
    # Check user's alert limit
    alert_count = await AlertRepository.count_user_alerts(message.from_user.id)
    if alert_count >= MAX_ALERTS_PER_USER:
        await message.answer(f"❌ Достигнут лимит алертов ({MAX_ALERTS_PER_USER})")
        return
    
    await message.answer("🔍 Проверяю токен...")
    
    # Validate token
    token = await price_fetcher.validate_token(token_query)
    if not token:
        await message.answer(
            f"❌ Токен <code>{token_query}</code> не найден\n"
            "Используйте /search для поиска",
            parse_mode="HTML"
        )
        return
    
    # Get current price for context
    info = await price_fetcher.get_token_info(token.id)
    current_price = info.current_price if info else None
    
    # Create alert
    condition = AlertCondition.ABOVE if condition_str == "above" else AlertCondition.BELOW
    alert = await AlertRepository.create(
        user_id=message.from_user.id,
        chat_id=message.chat.id,
        token_id=token.id,
        token_symbol=token.symbol,
        token_name=token.name,
        condition=condition,
        target_price=target_price
    )
    
    condition_text = "выше" if condition == AlertCondition.ABOVE else "ниже"
    condition_emoji = "📈" if condition == AlertCondition.ABOVE else "📉"
    
    current_text = f"\nТекущая цена: <code>${current_price:,.4f}</code>" if current_price else ""
    
    await message.answer(
        f"✅ <b>Алерт создан!</b>\n\n"
        f"🪙 {token.name} ({token.symbol})\n"
        f"{condition_emoji} Условие: {condition_text} <code>${target_price:,.4f}</code>"
        f"{current_text}\n\n"
        f"ID: <code>#{alert.id}</code>",
        parse_mode="HTML",
        reply_markup=get_alert_keyboard(alert.id)
    )


@router.message(Command("list"))
async def cmd_list(message: Message) -> None:
    """Handle /list command - show user's alerts."""
    alerts = await AlertRepository.get_user_alerts(message.from_user.id)
    
    if not alerts:
        await message.answer(
            "📭 У вас нет активных алертов\n"
            "Создайте новый: <code>/alert btc above 100000</code>",
            parse_mode="HTML"
        )
        return
    
    text = f"📋 <b>Ваши алерты ({len(alerts)}):</b>\n\n"
    
    for alert in alerts:
        condition_emoji = "📈" if alert.condition == AlertCondition.ABOVE else "📉"
        condition_text = "выше" if alert.condition == AlertCondition.ABOVE else "ниже"
        
        text += (
            f"<b>#{alert.id}</b> {alert.token_symbol}\n"
            f"{condition_emoji} {condition_text} <code>${alert.target_price:,.4f}</code>\n\n"
        )
    
    text += "Удалить: <code>/delete &lt;id&gt;</code>"
    
    await message.answer(
        text, 
        parse_mode="HTML",
        reply_markup=get_alerts_list_keyboard(alerts)
    )


@router.message(Command("delete"))
async def cmd_delete(message: Message) -> None:
    """Handle /delete command - delete an alert."""
    args = message.text.split()
    
    if len(args) < 2:
        await message.answer(
            "❓ Укажите ID алерта\n"
            "Пример: <code>/delete 1</code>\n"
            "Посмотреть ID: /list",
            parse_mode="HTML"
        )
        return
    
    try:
        alert_id = int(args[1].replace("#", ""))
    except ValueError:
        await message.answer("❌ ID должен быть числом")
        return
    
    deleted = await AlertRepository.delete(alert_id, message.from_user.id)
    
    if deleted:
        await message.answer(f"✅ Алерт #{alert_id} удалён")
    else:
        await message.answer("❌ Алерт не найден или не принадлежит вам")


# ============== Callback Handlers ==============

@router.callback_query(F.data.startswith("delete_alert:"))
async def callback_delete_alert(callback: CallbackQuery) -> None:
    """Handle alert deletion via inline button."""
    alert_id = int(callback.data.split(":")[1])
    deleted = await AlertRepository.delete(alert_id, callback.from_user.id)
    
    if deleted:
        await callback.answer("✅ Алерт удалён")
        # Update the message
        await callback.message.edit_text(
            callback.message.text + "\n\n<i>🗑 Удалено</i>",
            parse_mode="HTML"
        )
    else:
        await callback.answer("❌ Не удалось удалить", show_alert=True)


@router.callback_query(F.data.startswith("select_token:"))
async def callback_select_token(callback: CallbackQuery, state: FSMContext) -> None:
    """Handle token selection from search results."""
    token_id = callback.data.split(":")[1]
    
    await callback.message.answer(
        f"Выберите условие для <code>{token_id}</code>:",
        parse_mode="HTML",
        reply_markup=get_condition_keyboard(token_id)
    )
    await callback.answer()


# ============== Error Handler ==============

@router.error()
async def error_handler(event, exception: Exception) -> None:
    """Handle errors in this router."""
    logger.error(f"Error in handler: {exception}", exc_info=True)
