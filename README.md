# Price Alert Bot

Telegram bot for monitoring cryptocurrency prices and sending alerts when thresholds are reached.

## Features

- Price alerts for above/below conditions
- Token search by name or symbol
- Instant price lookup
- CoinGecko API with CoinMarketCap fallback
- Background monitoring with a configurable interval
- Docker-ready deployment

## Requirements

- Python 3.10+
- Telegram Bot token from @BotFather
- Optional: CoinGecko and CoinMarketCap API keys

## Configuration

Create a `.env` file from the example and set the required values:

```bash
cp .env.example .env
```

| Variable | Description | Default |
| --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Bot token | required |
| `COINGECKO_API_KEY` | CoinGecko API key | - |
| `CMC_API_KEY` | CoinMarketCap API key | - |
| `CHECK_INTERVAL` | Price check interval (seconds) | 60 |
| `ALERT_COOLDOWN_MINUTES` | Alert cooldown (minutes) | 5 |
| `DATABASE_URL` | SQLAlchemy URL | `sqlite+aiosqlite:///./data/alerts.db` |

## Running

Clone the repository:

```bash
git clone <repository-url>
cd PriceAlertBot
```

### Docker

```bash
docker-compose up -d
```

### Local

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.main
```

## Bot Commands

| Command | Description | Example |
| --- | --- | --- |
| `/start` | Start and show help | `/start` |
| `/alert` | Create an alert | `/alert btc above 100000` |
| `/price` | Show current price | `/price eth` |
| `/search` | Search for a token | `/search solana` |
| `/list` | List alerts | `/list` |
| `/delete` | Delete an alert | `/delete 1` |

## Project Structure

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

## Development

```bash
LOG_LEVEL=DEBUG python -m src.main
```

## License

MIT License
