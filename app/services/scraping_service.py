import httpx
from bs4 import BeautifulSoup
from typing import Dict, Any, Optional, List, Callable
from app.core.logging import logger
from app.core.config import settings
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type


class ScrapingService:
    def __init__(self):
        self.client = httpx.AsyncClient()
        self.scrapers: Dict[str, Callable[[str], Dict[str, Any]]] = {}

    def register_scraper(
        self, domain: str, scraper_func: Callable[[str], Dict[str, Any]]
    ):
        """
        Registers a custom scraping function for a given domain.
        The scraper_func should take HTML content as input and return a dictionary of extracted data.
        """
        self.scrapers[domain] = scraper_func
        logger.info(f"Registered scraper for domain: {domain}")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_fixed(2),
        retry=retry_if_exception_type(httpx.RequestError),
    )
    async def fetch_html(self, url: str) -> Optional[str]:
        """
        Fetches HTML content from a given URL.
        """
        logger.info(f"Fetching HTML from: {url}")
        try:
            response = await self.client.get(url, timeout=settings.SCRAPING_TIMEOUT)
            response.raise_for_status()
            return response.text
        except httpx.RequestError as e:
            logger.error(f"Error fetching HTML from {url}: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.warning(f"HTTP error fetching HTML from {url}: {e}")
            return None

    async def scrape_product_page(self, url: str) -> Dict[str, Any]:
        """
        Scrapes a product page using a registered scraper or a generic approach.
        """
        html_content = await self.fetch_html(url)
        if not html_content:
            return {}

        domain = self._get_domain_from_url(url)
        if domain and domain in self.scrapers:
            logger.info(f"Using custom scraper for {domain} on {url}")
            return self.scrapers[domain](html_content)
        else:
            logger.info(f"Using generic scraper for {url}")
            return self._generic_scrape(html_content)

    def _get_domain_from_url(self, url: str) -> Optional[str]:
        """Extracts the domain from a URL."""
        try:
            from urllib.parse import urlparse

            parsed_uri = urlparse(url)
            return parsed_uri.netloc
        except Exception as e:
            logger.error(f"Error parsing domain from URL {url}: {e}")
            return None

    def _generic_scrape(self, html_content: str) -> Dict[str, Any]:
        """
        A generic scraping function to extract basic information if no custom scraper is available.
        This can be enhanced with more sophisticated heuristics.
        """
        soup = BeautifulSoup(html_content, "html.parser")
        data = {}

        # Example: Extract title
        title_tag = soup.find("title")
        if title_tag:
            data["title"] = title_tag.get_text(strip=True)

        # Example: Extract meta description
        meta_description = soup.find("meta", attrs={"name": "description"})
        if meta_description and meta_description.get("content"):
            data["meta_description"] = meta_description["content"].strip()

        # Example: Extract main content text (can be noisy)
        main_content = soup.find("body")
        if main_content:
            # Remove script and style tags to clean up text
            for script_or_style in main_content(["script", "style"]):
                script_or_style.extract()
            data["full_text_content"] = main_content.get_text(separator=" ", strip=True)

        # Further enhancements could include:
        # - Schema.org (JSON-LD) data extraction
        # - Common product attribute patterns (e.g., price, brand, SKU)
        # - Heuristics for identifying product names and descriptions

        return data


scraping_service = ScrapingService()
