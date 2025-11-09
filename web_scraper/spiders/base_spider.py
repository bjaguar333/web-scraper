import scrapy
from scrapy_playwright.page import PageMethod
from urllib.parse import urljoin, urlparse
import logging

class BaseSpider(scrapy.Spider):
    custom_settings = {
        'PLAYWRIGHT_LAUNCH_OPTIONS': {
            "headless": True,
            "timeout": 30000,
        },
        'ROBOTSTXT_OBEY': False,
    }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.logger = logging.getLogger(self.name)
    
    def get_playwright_meta(self, wait_selector=None, wait_timeout=10000, additional_methods=None):
        """Generate Playwright meta configuration"""
        methods = []
        
        if wait_selector:
            methods.append(PageMethod("wait_for_selector", wait_selector, timeout=wait_timeout))
        
        if additional_methods:
            methods.extend(additional_methods)
            
        return {
            "playwright": True,
            "playwright_include_page": True,
            "playwright_page_methods": methods,
            "playwright_context_kwargs": {
                "ignore_https_errors": True,
            },
        }
    
    async def handle_page_timeout(self, page, url):
        """Handle page timeout gracefully"""
        try:
            await page.close()
            self.logger.warning(f"Page timeout for {url}")
        except Exception as e:
            self.logger.error(f"Error closing page: {e}")
    
    def should_follow_link(self, url, domain):
        """Determine if a link should be followed"""
        parsed_url = urlparse(url)
        return parsed_url.netloc.endswith(domain)
    
    def extract_all_links(self, response):
        """Extract all links from page"""
        links = []
        for href in response.css('a::attr(href)').getall():
            full_url = urljoin(response.url, href)
            if self.should_follow_link(full_url, self.allowed_domains[0]):
                links.append(full_url)
        return links