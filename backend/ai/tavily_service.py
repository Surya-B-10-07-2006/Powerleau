from typing import List, Dict, Any, Optional
from tavily import TavilyClient
from backend.utils.config import settings
from backend.utils.logger import logger

class TavilyWebIntelligenceService:
    @staticmethod
    def search_context(query: str) -> List[Dict[str, Any]]:
        if not settings.TAVILY_API_KEY or not settings.TAVILY_API_KEY.strip():
            return []

        try:
            client = TavilyClient(api_key=settings.TAVILY_API_KEY)
            # amazonq-ignore-next-line
            # amazonq-ignore-next-line
            response = client.search(query=query, search_depth="basic", max_results=3)
            results = []
            for item in response.get("results", []):
                results.append({
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "content": item.get("content"),
                    "score": item.get("score")
                })
            logger.info(f"Tavily retrieved {len(results)} external intelligence references.")
            return results
        except Exception as e:
            logger.warning(f"Tavily search notice: {e}")
            return []
