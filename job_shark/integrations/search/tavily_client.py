"""Tavily search client for job discovery."""

import asyncio
import logging
from typing import Optional
from tavily import AsyncTavilyClient
from job_shark.config.settings import get_settings
from job_shark.models.opportunity import RawSearchResult, SearchQuery

logger = logging.getLogger(__name__)


class TavilySearchClient:
    """Wrapper around Tavily API for internship searches."""

    def __init__(self, api_key: Optional[str] = None):
        self.settings = get_settings()
        self.api_key = api_key or self.settings.tavily_api_key
        if not self.api_key:
            raise ValueError("Tavily API key required. Set TAVILY_API_KEY in .env")
        self.client = AsyncTavilyClient(api_key=self.api_key)

    async def search(
        self,
        query: str,
        max_results: Optional[int] = None,
        search_depth: Optional[str] = None,
    ) -> list[RawSearchResult]:
        """Execute a single search query."""
        max_results = max_results or self.settings.tavily_max_results
        search_depth = search_depth or self.settings.tavily_search_depth

        logger.info(f"Searching Tavily: {query[:80]}...")
        try:
            response = await self.client.search(
                query=query,
                max_results=max_results,
                search_depth=search_depth,
                include_answer=False,
                include_raw_content=True,
            )
        except Exception as e:
            logger.error(f"Tavily search failed for '{query}': {e}")
            return []

        results = []
        for item in response.get("results", []):
            results.append(
                RawSearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    content=item.get("content", ""),
                    score=item.get("score", 0.0),
                    source="tavily",
                    query=query,
                    raw_data=item,
                )
            )

        logger.info(f"Found {len(results)} results for: {query}")
        return results

    async def search_multiple(
        self,
        queries: list[str],
        max_results: Optional[int] = None,
        search_depth: Optional[str] = None,
    ) -> list[RawSearchResult]:
        """Execute multiple search queries concurrently with deduplication."""
        semaphore = asyncio.Semaphore(3)

        async def bounded_search(query: str) -> list[RawSearchResult]:
            async with semaphore:
                return await self.search(query, max_results, search_depth)

        tasks = [bounded_search(q) for q in queries]
        all_results = await asyncio.gather(*tasks)

        seen_urls = set()
        unique_results = []
        for result_list in all_results:
            for result in result_list:
                url_str = str(result.url)
                if url_str not in seen_urls:
                    seen_urls.add(url_str)
                    unique_results.append(result)

        logger.info(f"Total unique results after {len(queries)} queries: {len(unique_results)}")
        return unique_results


def generate_search_queries() -> list[str]:
    """Generate search queries from hardcoded candidate preferences."""
    from job_shark.config.settings import get_search_queries
    return get_search_queries()