from .base_spider import BaseSpider
import scrapy

class AirbnbSpider(BaseSpider):
    name = "airbnb"
    allowed_domains = ["airbnb.com"]
    start_urls = ["https://www.airbnb.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(
                    wait_selector="[data-testid='explore-tabs']", 
                    wait_timeout=20000,
                    additional_methods=[]
                )
            )
    
    async def parse_homepage(self, response):
        page = response.meta["playwright_page"]
        
        # Extract location categories and navigation
        nav_data = {
            'destinations': [],
            'experience_types': []
        }
        
        # Destination cards
        dest_cards = response.css("[data-testid*='card-container']")
        for card in dest_cards[:5]:
            dest = {
                'name': card.css("img::attr(alt)").get(''),
                'image': card.css("img::attr(src)").get(''),
                'description': card.css("::text").get('').strip()
            }
            if dest['name']:
                nav_data['destinations'].append(dest)
        
        yield {
            'type': 'navigation',
            'url': response.url,
            'data': nav_data
        }
        
        await page.close()

class BookingSpider(BaseSpider):
    name = "booking"
    allowed_domains = ["booking.com"]
    start_urls = ["https://www.booking.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="#ss", wait_timeout=15000)
            )

class UberSpider(BaseSpider):
    name = "uber"
    allowed_domains = ["uber.com"]
    start_urls = ["https://www.uber.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="[data-baseweb='button']", wait_timeout=15000)
            )

class UberEatsSpider(BaseSpider):
    name = "ubereats"
    allowed_domains = ["ubereats.com"]
    start_urls = ["https://www.ubereats.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector="input[type='search']", wait_timeout=15000)
            )