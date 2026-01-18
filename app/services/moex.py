import httpx
from typing import List, Optional, Dict, Any

class MoexService:
    BASE_URL = "https://iss.moex.com/iss"

    async def get_stock_price(self, ticker: str) -> Optional[float]:
        """
        Get current price for a stock ticker (e.g., GAZP) on TQBR board.
        """
        url = f"{self.BASE_URL}/engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json?iss.meta=off"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                
                # Parse MOEX response format
                # marketdata -> data -> find row with LAST or LCURRENTPRICE
                marketdata = data.get('marketdata', {})
                columns = marketdata.get('columns', [])
                rows = marketdata.get('data', [])
                
                if not columns or not rows:
                    return None
                
                try:
                    last_idx = columns.index('LAST')
                except ValueError:
                    return None
                
                if rows:
                    price = rows[0][last_idx]
                    return float(price) if price else None
                    
            except Exception as e:
                print(f"Error fetching MOEX data for {ticker}: {e}")
                return None
        return None

    async def search_assets(self, query: str) -> List[Dict[str, Any]]:
        """
        Search for assets by name or ticker.
        """
        url = f"{self.BASE_URL}/securities.json?q={query}&iss.meta=off"
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                
                securities = data.get('securities', {})
                columns = securities.get('columns', [])
                rows = securities.get('data', [])
                
                results = []
                if columns and rows:
                    secid_idx = columns.index('secid')
                    shortname_idx = columns.index('shortname')
                    name_idx = columns.index('name')
                    
                    for row in rows[:10]: # Limit to 10 results
                        results.append({
                            "symbol": row[secid_idx],
                            "name": row[name_idx] or row[shortname_idx],
                            "type": "stock" # Simplified for now
                        })
                return results
            except Exception as e:
                print(f"Error searching MOEX: {e}")
                return []

moex_service = MoexService()
