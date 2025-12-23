"""Price fetching service with CoinGecko primary and CMC fallback."""

import aiohttp
import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from ..config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class TokenInfo:
    """Token information from API."""
    id: str
    symbol: str
    name: str
    current_price: float
    price_change_24h: float
    last_updated: datetime


@dataclass
class SearchResult:
    """Token search result."""
    id: str
    symbol: str
    name: str
    market_cap_rank: Optional[int] = None


class PriceCache:
    """Simple in-memory cache for prices."""
    
    def __init__(self, ttl_seconds: int = 30):
        self._cache: dict[str, tuple[float, datetime]] = {}
        self._ttl = timedelta(seconds=ttl_seconds)
    
    def get(self, token_id: str) -> Optional[float]:
        """Get cached price if not expired."""
        if token_id in self._cache:
            price, timestamp = self._cache[token_id]
            if datetime.utcnow() - timestamp < self._ttl:
                return price
            del self._cache[token_id]
        return None
    
    def set(self, token_id: str, price: float) -> None:
        """Cache a price."""
        self._cache[token_id] = (price, datetime.utcnow())
    
    def set_bulk(self, prices: dict[str, float]) -> None:
        """Cache multiple prices at once."""
        now = datetime.utcnow()
        for token_id, price in prices.items():
            self._cache[token_id] = (price, now)


class PriceFetcher:
    """Fetches crypto prices from CoinGecko with CMC fallback."""
    
    def __init__(self):
        self._cache = PriceCache(ttl_seconds=30)
        self._session: Optional[aiohttp.ClientSession] = None
        self._cmc_id_map: dict[str, int] = {}  # Maps CoinGecko IDs to CMC IDs
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session
    
    async def close(self) -> None:
        """Close the aiohttp session."""
        if self._session and not self._session.closed:
            await self._session.close()
    
    def _get_coingecko_headers(self) -> dict:
        """Get headers for CoinGecko API."""
        headers = {"Accept": "application/json"}
        if settings.coingecko_api_key:
            headers["x-cg-demo-api-key"] = settings.coingecko_api_key
        return headers
    
    def _get_cmc_headers(self) -> dict:
        """Get headers for CoinMarketCap API."""
        return {
            "Accept": "application/json",
            "X-CMC_PRO_API_KEY": settings.cmc_api_key
        }
    
    async def get_price(self, token_id: str) -> Optional[float]:
        """Get current price for a token."""
        # Check cache first
        cached = self._cache.get(token_id)
        if cached is not None:
            return cached
        
        # Try CoinGecko first
        price = await self._get_price_coingecko(token_id)
        
        # Fallback to CMC if CoinGecko fails and CMC key is configured
        if price is None and settings.cmc_api_key:
            price = await self._get_price_cmc(token_id)
        
        if price is not None:
            self._cache.set(token_id, price)
        
        return price
    
    async def get_prices_bulk(self, token_ids: list[str]) -> dict[str, float]:
        """Get prices for multiple tokens at once."""
        if not token_ids:
            return {}
        
        # Check cache
        result = {}
        missing = []
        for token_id in token_ids:
            cached = self._cache.get(token_id)
            if cached is not None:
                result[token_id] = cached
            else:
                missing.append(token_id)
        
        if not missing:
            return result
        
        # Fetch missing from CoinGecko
        fetched = await self._get_prices_bulk_coingecko(missing)
        
        # Cache and merge results
        self._cache.set_bulk(fetched)
        result.update(fetched)
        
        return result
    
    async def _get_price_coingecko(self, token_id: str) -> Optional[float]:
        """Get price from CoinGecko."""
        try:
            session = await self._get_session()
            url = f"{settings.coingecko_base_url}/simple/price"
            params = {"ids": token_id, "vs_currencies": "usd"}
            
            async with session.get(url, params=params, headers=self._get_coingecko_headers()) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if token_id in data and "usd" in data[token_id]:
                        return data[token_id]["usd"]
                elif resp.status == 429:
                    logger.warning("CoinGecko rate limit hit")
                else:
                    logger.error(f"CoinGecko error: {resp.status}")
        except Exception as e:
            logger.error(f"CoinGecko request failed: {e}")
        return None
    
    async def _get_prices_bulk_coingecko(self, token_ids: list[str]) -> dict[str, float]:
        """Get bulk prices from CoinGecko."""
        try:
            session = await self._get_session()
            url = f"{settings.coingecko_base_url}/simple/price"
            params = {"ids": ",".join(token_ids), "vs_currencies": "usd"}
            
            async with session.get(url, params=params, headers=self._get_coingecko_headers()) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return {
                        tid: data[tid]["usd"]
                        for tid in token_ids
                        if tid in data and "usd" in data[tid]
                    }
                elif resp.status == 429:
                    logger.warning("CoinGecko rate limit hit")
        except Exception as e:
            logger.error(f"CoinGecko bulk request failed: {e}")
        return {}
    
    async def _get_price_cmc(self, token_id: str) -> Optional[float]:
        """Get price from CoinMarketCap (fallback)."""
        if not settings.cmc_api_key:
            return None
        
        try:
            session = await self._get_session()
            # CMC uses symbols/slugs differently, try by symbol first
            url = f"{settings.cmc_base_url}/cryptocurrency/quotes/latest"
            params = {"slug": token_id}
            
            async with session.get(url, params=params, headers=self._get_cmc_headers()) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data.get("data"):
                        for coin_data in data["data"].values():
                            if coin_data.get("quote", {}).get("USD", {}).get("price"):
                                return coin_data["quote"]["USD"]["price"]
        except Exception as e:
            logger.error(f"CMC request failed: {e}")
        return None
    
    async def get_token_info(self, token_id: str) -> Optional[TokenInfo]:
        """Get detailed token information."""
        try:
            session = await self._get_session()
            url = f"{settings.coingecko_base_url}/coins/{token_id}"
            params = {
                "localization": "false",
                "tickers": "false",
                "market_data": "true",
                "community_data": "false",
                "developer_data": "false"
            }
            
            async with session.get(url, params=params, headers=self._get_coingecko_headers()) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    market = data.get("market_data", {})
                    return TokenInfo(
                        id=data["id"],
                        symbol=data["symbol"].upper(),
                        name=data["name"],
                        current_price=market.get("current_price", {}).get("usd", 0),
                        price_change_24h=market.get("price_change_percentage_24h", 0),
                        last_updated=datetime.utcnow()
                    )
        except Exception as e:
            logger.error(f"Failed to get token info: {e}")
        return None
    
    async def search_tokens(self, query: str) -> list[SearchResult]:
        """Search for tokens by name or symbol."""
        try:
            session = await self._get_session()
            url = f"{settings.coingecko_base_url}/search"
            params = {"query": query}
            
            async with session.get(url, params=params, headers=self._get_coingecko_headers()) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    coins = data.get("coins", [])[:10]  # Limit to 10 results
                    return [
                        SearchResult(
                            id=coin["id"],
                            symbol=coin["symbol"].upper(),
                            name=coin["name"],
                            market_cap_rank=coin.get("market_cap_rank")
                        )
                        for coin in coins
                    ]
        except Exception as e:
            logger.error(f"Token search failed: {e}")
        return []
    
    async def validate_token(self, query: str) -> Optional[SearchResult]:
        """Validate and find a token by symbol or name."""
        # First try exact match by common symbols
        common_aliases = {
            "btc": "bitcoin",
            "eth": "ethereum",
            "usdt": "tether",
            "bnb": "binancecoin",
            "xrp": "ripple",
            "sol": "solana",
            "ada": "cardano",
            "doge": "dogecoin",
            "dot": "polkadot",
            "matic": "matic-network",
            "shib": "shiba-inu",
            "ltc": "litecoin",
            "ton": "the-open-network",
        }
        
        query_lower = query.lower().strip()
        if query_lower in common_aliases:
            token_id = common_aliases[query_lower]
            info = await self.get_token_info(token_id)
            if info:
                return SearchResult(
                    id=info.id,
                    symbol=info.symbol,
                    name=info.name
                )
        
        # Otherwise search
        results = await self.search_tokens(query)
        if results:
            # Return best match (first result or exact symbol match)
            for r in results:
                if r.symbol.lower() == query_lower:
                    return r
            return results[0]
        
        return None


# Global instance
price_fetcher = PriceFetcher()
