# 🤖 Price Alert Bot

Telegram-бот для мониторинга цен криптовалют с уведомлениями при достижении заданных условий.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![aiogram](https://img.shields.io/badge/aiogram-3.16-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Возможности

- 📈 **Алерты цены** — уведомления когда цена выше/ниже заданной
- 🔍 **Поиск токенов** — по названию или символу
- 💵 **Текущие цены** — моментальная проверка цены любого токена
- 🔄 **CoinGecko + CMC** — основной API с fallback
- ⏱️ **Мониторинг 24/7** — автоматическая проверка каждые 60 секунд
- 🐳 **Docker Ready** — готов к деплою

## 🚀 Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone <repository-url>
cd PriceAlertBot
```

### 2. Настроить переменные окружения

```bash
cp .env.example .env
```

Отредактируйте `.env`:
```env
TELEGRAM_BOT_TOKEN=ваш_токен_от_BotFather
COINGECKO_API_KEY=опционально
CMC_API_KEY=опционально_для_fallback
```

### 3. Запуск

#### Docker (рекомендуется)
```bash
docker-compose up -d
```

#### Локально
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.main
```

## 📖 Команды бота

| Команда | Описание | Пример |
|---------|----------|--------|
| `/start` | Приветствие и справка | `/start` |
| `/alert` | Создать алерт | `/alert btc above 100000` |
| `/price` | Текущая цена | `/price eth` |
| `/search` | Поиск токена | `/search solana` |
| `/list` | Мои алерты | `/list` |
| `/delete` | Удалить алерт | `/delete 1` |

### Примеры использования

```
/alert btc above 100000   → Уведомить когда BTC выше $100,000
/alert eth below 3000     → Уведомить когда ETH ниже $3,000
/price sol               → Показать цену Solana
```

## 🏗️ Структура проекта

```
PriceAlertBot/
├── src/
│   ├── main.py              # Entry point
│   ├── config.py            # Pydantic settings
│   ├── bot/
│   │   ├── handlers.py      # Telegram handlers
│   │   └── keyboards.py     # Inline keyboards
│   ├── services/
│   │   ├── price_fetcher.py # CoinGecko/CMC API
│   │   └── alert_monitor.py # Background checker
│   └── database/
│       ├── models.py        # SQLAlchemy models
│       └── repository.py    # CRUD operations
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## ⚙️ Конфигурация

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `TELEGRAM_BOT_TOKEN` | Токен от @BotFather | **обязательно** |
| `COINGECKO_API_KEY` | API ключ CoinGecko | - |
| `CMC_API_KEY` | API ключ CoinMarketCap | - |
| `CHECK_INTERVAL` | Интервал проверки (сек) | 60 |
| `ALERT_COOLDOWN_MINUTES` | Кулдаун между алертами | 5 |
| `DATABASE_URL` | SQLAlchemy URL | `sqlite+aiosqlite:///./data/alerts.db` |

## 📊 API Rate Limits

| API | Free Tier |
|-----|-----------|
| CoinGecko | 30 req/min, 10K/month |
| CoinMarketCap | 30 req/min, 10K/month |

## 🔧 Разработка

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск в dev-режиме
LOG_LEVEL=DEBUG python -m src.main
```

## 📄 Лицензия

MIT License

---

**Сделано с ❤️ для криптосообщества**
