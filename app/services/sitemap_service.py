import httpx
from typing import List, Optional
from urllib.parse import urljoin
from lxml import etree
from app.core.logging import logger
from app.utils.xml_utils import parse_xml, find_elements_by_tag, get_element_text
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type

class SitemapService:
    def __init__(self):
        self.client = httpx.AsyncClient()

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2), retry=retry_if_exception_type(httpx.RequestError))
    async def fetch_sitemap(self, sitemap_url: str) -> Optional[str]:
        """
        Fetches the content of a sitemap URL.
        """
        logger.info(f"Fetching sitemap from: {sitemap_url}")
        try:
            response = await self.client.get(sitemap_url, timeout=10)
            response.raise_for_status()
            return response.text
        except httpx.RequestError as e:
            logger.error(f"Error fetching sitemap {sitemap_url}: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error fetching sitemap {sitemap_url}: {e}")
            return None

    async def parse_sitemap_urls(self, sitemap_content: str) -> List[str]:
        """
        Parses sitemap XML content and extracts all URLs.
        Handles sitemap indexes and nested sitemaps.
        """
        urls = []
        root = parse_xml(sitemap_content)
        if root is None:
            return []

        # Check if it's a sitemap index
        sitemap_tags = find_elements_by_tag(root, "sitemap")
        if sitemap_tags:
            logger.info("Detected sitemap index, parsing nested sitemaps.")
            nested_sitemap_urls = [get_element_text(loc) for loc in find_elements_by_tag(root, "loc") if get_element_text(loc)]
            for nested_url in nested_sitemap_urls:
                nested_content = await self.fetch_sitemap(nested_url)
                if nested_content:
                    urls.extend(await self.parse_sitemap_urls(nested_content))
            return urls

        # Otherwise, it's a regular sitemap
        loc_tags = find_elements_by_tag(root, "loc")
        for loc in loc_tags:
            url = get_element_text(loc)
            if url:
                urls.append(url)
        logger.info(f"Parsed {len(urls)} URLs from sitemap.")
        return urls

    @retry(stop=stop_after_attempt(3), wait=wait_fixed(2), retry=retry_if_exception_type(httpx.RequestError))
    async def fetch_webpage_content(self, url: str) -> Optional[str]:
        """
        Fetches the content of a single webpage.
        """
        logger.info(f"Fetching webpage content from: {url}")
        try:
            response = await self.client.get(url, timeout=15)
            response.raise_for_status()
            return response.text
        except httpx.RequestError as e:
            logger.error(f"Error fetching webpage {url}: {e}")
            raise
        except httpx.HTTPStatusError as e:
            logger.warning(f"HTTP error fetching webpage {url}: {e}")
            return None
async def validate_sitemap(url: str) -> bool:
    """
    Validates if a website has a sitemap.
    Returns True if a valid sitemap is found, False otherwise.
    """
    service = SitemapService()
    try:
        # Common sitemap locations
        sitemap_locations = [
            "sitemap.xml",
            "sitemap_index.xml",
            "sitemap/sitemap.xml",
            "robots.txt"  # To check for Sitemap: directive
        ]
        
        for location in sitemap_locations:
            sitemap_url = urljoin(url, location)
            logger.info(f"Checking sitemap at: {sitemap_url}")
            
            if location == "robots.txt":
                # Check robots.txt for sitemap directive
                content = await service.fetch_sitemap(sitemap_url)
                if content and "Sitemap:" in content:
                    return True
                continue
                
            content = await service.fetch_sitemap(sitemap_url)
            if content:
                try:
                    urls = await service.parse_sitemap_urls(content)
                    if urls:
                        return True
                except Exception as e:
                    logger.warning(f"Error parsing sitemap at {sitemap_url}: {e}")
                    continue
        
        return False
    except Exception as e:
        logger.error(f"Error validating sitemap for {url}: {e}")
        return False
    finally:
        await service.client.aclose()

sitemap_service = SitemapService()
