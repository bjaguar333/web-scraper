# -*- coding: utf-8 -*-
import scrapy
import re
from decimal import Decimal
from typing import Dict, List, Any
from web_scraper.spiders.base_spider import BaseSpider
from scrapy_playwright.page import PageMethod


class EcommerceSpider(BaseSpider):
    """
    Advanced ecommerce spider for product data extraction.
    Supports:
    - Product listings and detail pages
    - Price monitoring and currency conversion
    - Stock availability detection
    - Review and rating extraction
    - Category navigation
    """
    
    name = "ecommerce_spider"
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.extracted_products = set()  # Track already extracted products
    
    def get_page_methods(self) -> List[PageMethod]:
        """Enhanced page methods for ecommerce sites."""
        methods = super().get_page_methods()
        
        # Additional waits for ecommerce sites
        methods.extend([
            PageMethod('wait_for_selector', '.product, .item, [data-product]', timeout=5000),
            PageMethod('wait_for_timeout', 3000),  # Extra wait for dynamic content
        ])
        
        return methods
    
    async def extract_data(self, response: Response) -> Dict[str, Any]:
        """Enhanced extraction for ecommerce data."""
        page_type = self.detect_page_type(response)
        
        if page_type == 'product_list':
            return await self.extract_product_list(response)
        elif page_type == 'product_detail':
            return await self.extract_product_detail(response)
        elif page_type == 'category':
            return await self.extract_category_data(response)
        
        return await super().extract_data(response)
    
    def detect_page_type(self, response: Response) -> str:
        """Detect the type of ecommerce page."""
        url = response.url.lower()
        content = response.text.lower()
        
        # Check URL patterns
        if any(pattern in url for pattern in ['/product/', '/item/', '/p/']):
            return 'product_detail'
        elif any(pattern in url for pattern in ['/category/', '/department/', '/shop/']):
            return 'category'
        elif any(pattern in content for pattern in ['product-grid', 'product-list', 'search-results']):
            return 'product_list'
        
        # Check HTML structure
        if response.css('.product-detail, .product-main, [itemtype="http://schema.org/Product"]'):
            return 'product_detail'
        elif response.css('.product-grid, .products-grid, .search-results'):
            return 'product_list'
        
        return 'unknown'
    
    async def extract_product_list(self, response: Response) -> Dict[str, Any]:
        """Extract multiple products from listing pages."""
        products = []
        
        # Try different product container selectors
        product_selectors = [
            '.product-item', '.product-card', '.item', '.product',
            '[data-product-id]', '.search-result-item'
        ]
        
        for selector in product_selectors:
            for product_element in response.css(selector):
                product_data = self.extract_product_from_element(product_element, response)
                if product_data and self.is_valid_product(product_data):
                    products.append(product_data)
        
        return {'products': products}
    
    async def extract_product_detail(self, response: Response) -> Dict[str, Any]:
        """Extract detailed product information."""
        product_data = {
            'url': response.url,
            'title': self.extract_product_title(response),
            'price': self.extract_price(response),
            'original_price': self.extract_original_price(response),
            'currency': self.extract_currency(response),
            'availability': self.extract_availability(response),
            'description': self.extract_description(response),
            'images': self.extract_images(response),
            'sku': self.extract_sku(response),
            'brand': self.extract_brand(response),
            'categories': self.extract_categories(response),
            'reviews': self.extract_reviews(response),
            'rating': self.extract_rating(response),
            'specifications': self.extract_specifications(response),
        }
        
        # Clean and validate
        product_data = {k: v for k, v in product_data.items() if v is not None}
        
        return {'product_detail': [product_data]}
    
    def extract_product_from_element(self, element, response: Response) -> Dict[str, Any]:
        """Extract product data from a product element in listing."""
        return {
            'url': self.extract_product_url(element, response),
            'title': self.extract_text(element, ['.product-title', '.name', 'h3', 'h4']),
            'price': self.extract_price_from_element(element),
            'original_price': self.extract_original_price_from_element(element),
            'image': self.extract_image_url(element, response),
            'sku': self.extract_sku_from_element(element),
        }
    
    def extract_product_title(self, response: Response) -> str:
        """Extract product title from detail page."""
        selectors = [
            'h1.product-title', 'h1.product-name', 
            '[itemprop="name"]', '.product-main h1',
            'title::text'
        ]
        return self.extract_using_selectors(response, selectors)
    
    def extract_price(self, response: Response) -> Decimal:
        """Extract current price with currency handling."""
        price_selectors = [
            '.price', '.current-price', '[itemprop="price"]',
            '.sales-price', '.offer-price'
        ]
        
        price_text = self.extract_using_selectors(response, price_selectors)
        return self.parse_price(price_text)
    
    def extract_original_price(self, response: Response) -> Decimal:
        """Extract original price if on sale."""
        selectors = [
            '.original-price', '.old-price', '.was-price',
            '[itemprop="originalPrice"]'
        ]
        
        price_text = self.extract_using_selectors(response, selectors)
        return self.parse_price(price_text)
    
    def parse_price(self, price_text: str) -> Decimal:
        """Parse price string to Decimal."""
        if not price_text:
            return None
        
        # Remove currency symbols and extra text
        clean_text = re.sub(r'[^\d.,]', '', price_text)
        
        try:
            # Handle different decimal separators
            if ',' in clean_text and '.' in clean_text:
                # European format: 1.234,56
                clean_text = clean_text.replace('.', '').replace(',', '.')
            elif ',' in clean_text:
                # Some European formats use comma as decimal
                if clean_text.count(',') == 1 and len(clean_text.split(',')[1]) <= 2:
                    clean_text = clean_text.replace(',', '.')
                else:
                    clean_text = clean_text.replace(',', '')
            
            return Decimal(clean_text)
        except:
            return None
    
    def extract_currency(self, response: Response) -> str:
        """Extract currency information."""
        # Check meta tags and content for currency
        currency = response.css('[itemprop="priceCurrency"]::attr(content)').get()
        if currency:
            return currency
        
        # Extract from price text
        price_text = self.extract_using_selectors(response, ['.price', '[itemprop="price"]'])
        if price_text:
            currency_symbols = {
                '$': 'USD', '€': 'EUR', '£': 'GBP', '¥': 'JPY',
                '₹': 'INR', '₽': 'RUB', '₩': 'KRW'
            }
            
            for symbol, code in currency_symbols.items():
                if symbol in price_text:
                    return code
        
        return None
    
    def extract_availability(self, response: Response) -> str:
        """Extract stock availability information."""
        availability_selectors = [
            '.stock', '.availability', '[itemprop="availability"]',
            '.in-stock', '.out-of-stock'
        ]
        
        availability_text = self.extract_using_selectors(response, availability_selectors)
        
        if availability_text:
            available_indicators = ['in stock', 'available', 'ready to ship']
            unavailable_indicators = ['out of stock', 'sold out', 'unavailable']
            
            text_lower = availability_text.lower()
            if any(indicator in text_lower for indicator in available_indicators):
                return 'in_stock'
            elif any(indicator in text_lower for indicator in unavailable_indicators):
                return 'out_of_stock'
        
        return 'unknown'
    
    def extract_description(self, response: Response) -> str:
        """Extract product description."""
        selectors = [
            '.product-description', '[itemprop="description"]',
            '.description', '.product-details'
        ]
        
        description = self.extract_using_selectors(response, selectors, attr='html')
        if description:
            # Clean HTML tags
            cleaned = re.sub(r'<[^>]+>', ' ', description)
            return ' '.join(cleaned.split())
        
        return None
    
    def extract_images(self, response: Response) -> List[str]:
        """Extract product images."""
        image_urls = []
        
        # Main image
        main_selectors = [
            '.main-image img', '.product-image img',
            '[itemprop="image"]', '.gallery-main img'
        ]
        
        for selector in main_selectors:
            images = response.css(selector)
            for img in images:
                src = img.attrib.get('src') or img.attrib.get('data-src')
                if src and src not in image_urls:
                    image_urls.append(response.urljoin(src))
        
        # Gallery images
        gallery_selectors = ['.gallery-thumb img', '.thumbnail img']
        for selector in gallery_selectors:
            images = response.css(selector)
            for img in images:
                src = img.attrib.get('src') or img.attrib.get('data-src')
                if src and src not in image_urls:
                    image_urls.append(response.urljoin(src))
        
        return image_urls
    
    def extract_sku(self, response: Response) -> str:
        """Extract product SKU."""
        selectors = [
            '[itemprop="sku"]', '.product-sku', '.sku',
            'meta[property="product:sku"]::attr(content)'
        ]
        
        return self.extract_using_selectors(response, selectors)
    
    def extract_brand(self, response: Response) -> str:
        """Extract product brand."""
        selectors = [
            '[itemprop="brand"]', '.product-brand', '.brand',
            'meta[property="product:brand"]::attr(content)'
        ]
        
        return self.extract_using_selectors(response, selectors)
    
    def extract_categories(self, response: Response) -> List[str]:
        """Extract product categories."""
        categories = []
        
        # Breadcrumb categories
        breadcrumb_selectors = ['.breadcrumb a', '.breadcrumbs a']
        for selector in breadcrumb_selectors:
            for element in response.css(selector):
                category = element.css('::text').get()
                if category and category.lower() not in ['home', 'main']:
                    categories.append(category.strip())
        
        return categories if categories else None
    
    def extract_reviews(self, response: Response) -> Dict[str, Any]:
        """Extract review information."""
        # This is a simplified implementation
        # Advanced version would extract individual reviews
        return None
    
    def extract_rating(self, response: Response) -> float:
        """Extract product rating."""
        rating_selectors = [
            '[itemprop="ratingValue"]', '.product-rating',
            '.rating-value', '[data-rating]'
        ]
        
        rating_text = self.extract_using_selectors(response, rating_selectors)
        if rating_text:
            try:
                return float(re.search(r'[\d.]+', rating_text).group())
            except:
                pass
        
        return None
    
    def extract_specifications(self, response: Response) -> Dict[str, str]:
        """Extract product specifications/attributes."""
        specs = {}
        
        # Common specification patterns
        spec_tables = response.css('.specifications table, .attributes table')
        for table in spec_tables:
            rows = table.css('tr')
            for row in rows:
                cells = row.css('td, th')
                if len(cells) >= 2:
                    key = cells[0].css('::text').get('').strip()
                    value = cells[1].css('::text').get('').strip()
                    if key and value:
                        specs[key] = value
        
        return specs if specs else None
    
    def extract_using_selectors(self, response: Response, selectors: List[str], attr: str = 'text') -> str:
        """Extract content using multiple selector attempts."""
        for selector in selectors:
            element = response.css(selector).first()
            if element:
                if attr == 'text':
                    return element.css('::text').get('').strip()
                elif attr == 'html':
                    return element.get()
                else:
                    return element.attrib.get(attr, '')
        return None
    
    def is_valid_product(self, product_data: Dict) -> bool:
        """Validate extracted product data."""
        required_fields = ['title', 'price']
        return all(product_data.get(field) for field in required_fields)
    
    def handle_navigation(self, response: Response):
        """Enhanced navigation for ecommerce sites."""
        yield from super().handle_navigation(response)
        
        # Additional ecommerce-specific navigation
        page_type = self.detect_page_type(response)
        
        if page_type == 'category':
            # Extract and follow subcategory links
            subcategory_selectors = ['.subcategories a', '.category-list a']
            for selector in subcategory_selectors:
                for link in response.css(selector):
                    url = link.attrib.get('href')
                    if url:
                        yield self.create_request(
                            url=response.urljoin(url),
                            callback=self.parse_page,
                            meta={'page_type': 'category'}
                        )