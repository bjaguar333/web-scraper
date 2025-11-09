from .base_spider import BaseSpider
from scrapy_playwright.page import PageMethod
import json

class AmazonSpider(BaseSpider):
    name = "amazon"
    allowed_domains = ["amazon.com"]
    start_urls = ["https://www.amazon.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="#nav-main", wait_timeout=15000)
            )
    
    async def parse_homepage(self, response):
        page = response.meta["playwright_page"]
        
        # Extract navigation structure
        nav_data = {
            'categories': [],
            'departments': []
        }
        
        # Main navigation
        nav_items = response.css('#nav-main .nav-a')
        for item in nav_items:
            category = {
                'name': item.css('::text').get('').strip(),
                'url': item.css('::attr(href)').get()
            }
            if category['name']:
                nav_data['categories'].append(category)
        
        # Department links
        dept_items = response.css('#nav-shop .nav-a')
        for item in dept_items:
            dept = {
                'name': item.css('::text').get('').strip(),
                'url': item.css('::attr(href)').get()
            }
            if dept['name']:
                nav_data['departments'].append(dept)
        
        yield {
            'type': 'navigation',
            'url': response.url,
            'data': nav_data
        }
        
        # Follow department links
        for dept in nav_data['departments'][:3]:  # Limit for demo
            if dept['url']:
                yield response.follow(
                    dept['url'],
                    callback=self.parse_category,
                    meta=self.get_playwright_meta(wait_selector="[data-component-type='s-search-result']", wait_timeout=15000)
                )
        
        await page.close()
    
    async def parse_category(self, response):
        page = response.meta["playwright_page"]
        
        products = []
        product_elements = response.css("[data-component-type='s-search-result']")
        
        for product in product_elements:
            product_data = {
                'title': product.css("h2 a span::text").get('').strip(),
                'url': response.urljoin(product.css("h2 a::attr(href)").get('')),
                'price': product.css(".a-price .a-offscreen::text").get('').strip(),
                'rating': product.css(".a-icon-alt::text").get(''),
                'image': product.css(".s-image::attr(src)").get('')
            }
            if product_data['title']:
                products.append(product_data)
        
        yield {
            'type': 'products',
            'url': response.url,
            'products': products
        }
        
        await page.close()

class WalmartSpider(BaseSpider):
    name = "walmart"
    allowed_domains = ["walmart.com"]
    start_urls = ["https://www.walmart.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="[data-automation-id='main-nav']", wait_timeout=15000)
            )
    
    async def parse_homepage(self, response):
        page = response.meta["playwright_page"]
        
        # Extract navigation and department data
        nav_data = self.extract_walmart_navigation(response)
        
        yield {
            'type': 'navigation',
            'url': response.url,
            'data': nav_data
        }
        
        await page.close()
    
    def extract_walmart_navigation(self, response):
        nav_data = {
            'departments': [],
            'services': []
        }
        
        # Department extraction
        dept_links = response.css("[data-automation-id='main-nav'] a")
        for link in dept_links:
            dept = {
                'name': link.css("::text").get('').strip(),
                'url': link.css("::attr(href)").get('')
            }
            if dept['name'] and len(dept['name']) > 2:
                nav_data['departments'].append(dept)
        
        return nav_data

class EbaySpider(BaseSpider):
    name = "ebay"
    allowed_domains = ["ebay.com"]
    start_urls = ["https://www.ebay.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="#gh-shop-a", wait_timeout=15000)
            )

class EtsySpider(BaseSpider):
    name = "etsy"
    allowed_domains = ["etsy.com"]
    start_urls = ["https://www.etsy.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="[data-ui='top-nav-category-link']", wait_timeout=15000)
            )