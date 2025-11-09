from .base_spider import BaseSpider
import scrapy

class RecipeSpider(BaseSpider):
    """Base spider for recipe websites"""
    
    def extract_recipe_data(self, response):
        """Common recipe extraction pattern"""
        return {
            'title': response.css('h1::text').get('').strip(),
            'ingredients': response.css('[class*="ingredient"] ::text').getall(),
            'instructions': response.css('[class*="instruction"] ::text').getall(),
            'prep_time': response.css('[class*="time"] ::text').get(''),
            'servings': response.css('[class*="serving"] ::text').get('')
        }

class AllRecipesSpider(RecipeSpider):
    name = "allrecipes"
    allowed_domains = ["allrecipes.com"]
    start_urls = ["https://www.allrecipes.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector=".card__title", wait_timeout=15000)
            )

class FoodNetworkSpider(RecipeSpider):
    name = "food52"
    allowed_domains = ["food52.com"]
    start_urls = ["https://www.food52.com/"]
    
    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                callback=self.parse_homepage,
                meta=self.get_playwright_meta(wait_selector=".card__title", wait_timeout=15000)
            )

# Add similar spiders for other food websites
food_sites = [
    'pinchofyum', 'budgetbytes', 'smittenkitchen', 'damndelicious',
    'simplyrecipes', 'minimalistbaker', 'halfbakedharvest', 'joythebaker',
    'foodiecrush', 'kingarthurbaking', 'thekitchn', 'loveandlemons',
    'thepioneerwoman'
]

for site in food_sites:
    spider_class = type(
        f"{site.title().replace('', '')}Spider",
        (RecipeSpider,),
        {
            'name': site,
            'allowed_domains': [f"{site}.com"],
            'start_urls': [f"https://www.{site}.com/"]
        }
    )
    globals()[spider_class.__name__] = spider_class