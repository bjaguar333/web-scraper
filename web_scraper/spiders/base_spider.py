# -*- coding: utf-8 -*-
import scrapy
from typing import Dict, List, Optional, Any
from pathlib import Path
import json

from web_scraper.utils.config_loader import ConfigLoader
from web_scraper.utils.selector_detector import SelectorDetector
from web_scraper.middleware.anti_detection import AntiDetectionMiddleware
from web_scraper.middleware.error_handler import ErrorHandlerMiddleware


class BaseSpider(scrapy.Spider):
    """
    Base spider with AI-powered features and advanced configuration.
    Provides common functionality for all specialized spiders.
    """
    
    # Default configuration
    default_config = {
        "name": "base_spider",
        "description": "Base spider with AI-powered features",
        "scraping_rules": {
            "allowed_domains": [],
            "start_urls": [],
            "js_render": False,
            "max_depth": 3,
            "request_delay": 2.0,
            "timeout": 30,
            "max_pages": 1000,
        },
        "extraction_rules": {
            "auto_detect": True,
            "fields": {}
        },
        "navigation_rules": {
            "pagination": {},
            "follow_links": {}
        },
        "output_settings": {
            "format": "json",
            "batch_size": 1000
        },
        "anti_detection": {
            "user_agent_rotation": True,
            "proxy_rotation": False,
            "browser_fingerprinting": True,
            "request_throttling": True
        }
    }
    
    def __init__(self, config_path: str = None, config_data: Dict = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Load configuration
        self.config = self._load_configuration(config_path, config_data)
        
        # Initialize utilities
        self.selector_detector = SelectorDetector()
        
        # Apply configuration to spider attributes
        self._apply_configuration()
        
        # Setup logging
        self._setup_logging()
    
    def _load_configuration(self, config_path: str, config_data: Dict) -> Dict:
        """Load and validate spider configuration."""
        try:
            if config_path or config_data:
                config = ConfigLoader.load_config(config_path, config_data)
            else:
                # Use default configuration
                config = self.default_config.copy()
            
            # Merge with class-specific configuration
            if hasattr(self, 'class_config'):
                config = ConfigLoader.merge_configs(config, self.class_config)
            
            self.logger.info(f"Configuration loaded for spider: {config['name']}")
            return config
            
        except Exception as e:
            self.logger.error(f"Configuration loading failed: {e}")
            return self.default_config.copy()
    
    def _apply_configuration(self):
        """Apply configuration settings to spider attributes."""
        scraping_rules = self.config.get('scraping_rules', {})
        
        # Set basic spider attributes
        self.name = self.config.get('name', self.name)
        self.allowed_domains = scraping_rules.get('allowed_domains', [])
        self.start_urls = scraping_rules.get('start_urls', [])
        
        # Set custom settings
        self.custom_settings = self._build_custom_settings()
        
        # Initialize extraction rules
        self.extraction_rules = self.config.get('extraction_rules', {})
        self.navigation_rules = self.config.get('navigation_rules', {})
    
    def _build_custom_settings(self) -> Dict:
        """Build custom settings dictionary from configuration."""
        scraping_rules = self.config.get('scraping_rules', {})
        anti_detection = self.config.get('anti_detection', {})
        output_settings = self.config.get('output_settings', {})
        
        settings = {
            # Basic settings
            'DOWNLOAD_DELAY': scraping_rules.get('request_delay', 2.0),
            'DOWNLOAD_TIMEOUT': scraping_rules.get('timeout', 30),
            'DEPTH_LIMIT': scraping_rules.get('max_depth', 3),
            'CLOSESPIDER_PAGECOUNT': scraping_rules.get('max_pages', 1000),
            
            # Anti-detection settings
            'USER_AGENT_ROTATION': anti_detection.get('user_agent_rotation', True),
            'PROXY_ROTATION': anti_detection.get('proxy_rotation', False),
            'BROWSER_FINGERPRINTING': anti_detection.get('browser_fingerprinting', True),
            'REQUEST_THROTTLING': anti_detection.get('request_throttling', True),
            
            # Output settings
            'OUTPUT_DIR': 'output',
            'BATCH_SIZE': output_settings.get('batch_size', 1000),
            
            # Middleware
            'DOWNLOADER_MIDDLEWARES': {
                'web_scraper.middleware.anti_detection.AntiDetectionMiddleware': 543,
                'web_scraper.middleware.error_handler.ErrorHandlerMiddleware': 544,
            },
            
            # Pipelines
            'ITEM_PIPELINES': {
                'web_scraper.pipelines.validation.DataValidationPipeline': 300,
                'web_scraper.pipelines.cleaning.DataCleaningPipeline': 400,
                'web_scraper.pipelines.storage.DataStoragePipeline': 500,
            },
        }
        
        # Add proxy settings if enabled
        if anti_detection.get('proxy_rotation', False):
            proxy_list = anti_detection.get('proxy_list', [])
            if proxy_list:
                settings['ROTATING_PROXY_LIST'] = proxy_list
        
        return settings
    
    def _setup_logging(self):
        """Setup enhanced logging for the spider."""
        self.logger.info(f"Spider {self.name} initialized with configuration:")
        self.logger.info(f"- Allowed domains: {self.allowed_domains}")
        self.logger.info(f"- Start URLs: {len(self.start_urls)}")
        self.logger.info(f"- Auto-detection: {self.extraction_rules.get('auto_detect', False)}")
    
    async def parse(self, response):
        """
        Default parse method with AI-powered selector detection.
        Override this in child classes for specific parsing logic.
        """
        self.logger.info(f"Parsing page: {response.url}")
        
        # Auto-detect selectors if enabled
        if self.extraction_rules.get('auto_detect', False):
            await self._auto_detect_selectors(response)
        
        # Extract data based on configured rules
        items = self._extract_data(response)
        
        # Follow links based on navigation rules
        yield from self._follow_links(response)
        
        # Yield extracted items
        for item in items:
            yield item
    
    async def _auto_detect_selectors(self, response):
        """Auto-detect CSS selectors for target fields."""
        target_fields = self._get_target_fields()
        
        if target_fields:
            detected_selectors = await self.selector_detector.detect_selectors(response, target_fields)
            
            if detected_selectors:
                self.logger.info(f"Auto-detected selectors: {detected_selectors}")
                
                # Update extraction rules with detected selectors
                if 'auto_detected_selectors' not in self.extraction_rules:
                    self.extraction_rules['auto_detected_selectors'] = {}
                
                self.extraction_rules['auto_detected_selectors'].update(detected_selectors)
    
    def _get_target_fields(self) -> List[str]:
        """Get target fields for auto-detection."""
        fields_config = self.extraction_rules.get('fields', {})
        return list(fields_config.keys())
    
    def _extract_data(self, response) -> List[Dict]:
        """Extract data from response using configured rules."""
        items = []
        
        # Get container selector for items
        container_selector = self._get_container_selector()
        
        if container_selector:
            # Extract multiple items from container
            for container in response.css(container_selector):
                item = self._extract_item_from_container(container)
                if item:
                    items.append(item)
        else:
            # Extract single item from page
            item = self._extract_single_item(response)
            if item:
                items.append(item)
        
        return items
    
    def _get_container_selector(self) -> Optional[str]:
        """Get CSS selector for item containers."""
        # First try auto-detected selectors
        auto_selectors = self.extraction_rules.get('auto_detected_selectors', {})
        if 'container' in auto_selectors:
            return auto_selectors['container']
        
        # Then try configured selectors
        container_rules = self.extraction_rules.get('container', {})
        return container_rules.get('selector')
    
    def _extract_item_from_container(self, container) -> Optional[Dict]:
        """Extract item data from a container element."""
        item = {}
        
        # Extract fields using configured or auto-detected selectors
        fields_config = self.extraction_rules.get('fields', {})
        
        for field_name, field_config in fields_config.items():
            field_value = self._extract_field(container, field_name, field_config)
            if field_value is not None:
                item[field_name] = field_value
        
        return item if item else None
    
    def _extract_single_item(self, response) -> Optional[Dict]:
        """Extract data for single-item pages."""
        return self._extract_item_from_container(response)
    
    def _extract_field(self, selector, field_name: str, field_config: Dict) -> Any:
        """Extract a specific field using CSS selector."""
        # Get selector from configuration or auto-detection
        css_selector = field_config.get('selector')
        
        if not css_selector:
            # Try auto-detected selector
            auto_selectors = self.extraction_rules.get('auto_detected_selectors', {})
            css_selector = auto_selectors.get(field_name)
        
        if not css_selector:
            self.logger.warning(f"No selector configured for field: {field_name}")
            return None
        
        # Extract value based on configuration
        extraction_method = field_config.get('method', 'text')
        attribute = field_config.get('attr')
        
        try:
            if extraction_method == 'text':
                if attribute:
                    value = selector.css(f'{css_selector}::attr({attribute})').get()
                else:
                    value = selector.css(f'{css_selector}::text').get()
            elif extraction_method == 'html':
                value = selector.css(css_selector).get()
            else:
                value = selector.css(css_selector).get()
            
            # Apply processor if specified
            processor = field_config.get('processor')
            if processor and value:
                value = self._apply_processor(value, processor)
            
            return value.strip() if value and isinstance(value, str) else value
            
        except Exception as e:
            self.logger.warning(f"Error extracting field {field_name}: {e}")
            return None
    
    def _apply_processor(self, value: str, processor: str) -> str:
        """Apply value processor to extracted data."""
        processors = {
            'strip': lambda x: x.strip(),
            'lower': lambda x: x.lower(),
            'upper': lambda x: x.upper(),
            'title': lambda x: x.title(),
            'url_join': self._join_url,
            'number': self._extract_number,
        }
        
        if processor in processors:
            return processors[processor](value)
        
        return value
    
    def _join_url(self, url: str) -> str:
        """Join relative URL with base URL."""
        # This would be implemented based on the current response context
        return url
    
    def _extract_number(self, text: str) -> Optional[float]:
        """Extract number from text."""
        import re
        numbers = re.findall(r'\d+\.?\d*', text)
        return float(numbers[0]) if numbers else None
    
    def _follow_links(self, response):
        """Follow links based on navigation rules."""
        navigation_rules = self.navigation_rules.get('follow_links', {})
        
        # Follow pagination links
        yield from self._follow_pagination(response)
        
        # Follow content links
        yield from self._follow_content_links(response, navigation_rules)
    
    def _follow_pagination(self, response):
        """Follow pagination links."""
        pagination_rules = self.navigation_rules.get('pagination', {})
        next_page_selector = pagination_rules.get('next_page_selector')
        
        if next_page_selector:
            next_page_url = response.css(next_page_selector).attrib.get('href')
            if next_page_url:
                yield response.follow(next_page_url, self.parse)
    
    def _follow_content_links(self, response, navigation_rules):
        """Follow content links based on rules."""
        link_selectors = navigation_rules.get('selectors', [])
        allowed_patterns = navigation_rules.get('allowed_patterns', [])
        forbidden_patterns = navigation_rules.get('forbidden_patterns', [])
        
        for selector in link_selectors:
            for link in response.css(selector):
                url = link.attrib.get('href')
                
                if url and self._should_follow_link(url, allowed_patterns, forbidden_patterns):
                    yield response.follow(url, self.parse)
    
    def _should_follow_link(self, url: str, allowed_patterns: List[str], forbidden_patterns: List[str]) -> bool:
        """Determine if a link should be followed based on patterns."""
        # Check forbidden patterns first
        for pattern in forbidden_patterns:
            if pattern in url:
                return False
        
        # Check allowed patterns
        if allowed_patterns:
            for pattern in allowed_patterns:
                if pattern in url:
                    return True
            return False  # No allowed pattern matched
        
        return True  # Follow if no restrictions
    
    def handle_error(self, failure):
        """Handle request errors with custom logic."""
        self.logger.error(f"Request failed: {failure.value}")
        
        # Implement custom error handling logic here
        # For example, retry with different parameters, skip URL, etc.
        
        return None
    
    def save_configuration(self, file_path: str, format: str = 'json'):
        """Save current configuration to file."""
        try:
            ConfigLoader.save_config(self.config, file_path, format)
            self.logger.info(f"Configuration saved to: {file_path}")
        except Exception as e:
            self.logger.error(f"Failed to save configuration: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get spider statistics."""
        return {
            'name': self.name,
            'start_urls_count': len(self.start_urls),
            'allowed_domains': self.allowed_domains,
            'config': self.config,
            'extraction_rules': self.extraction_rules,
        }


class EcommerceSpider(BaseSpider):
    """
    Specialized spider for e-commerce websites.
    Includes common e-commerce extraction patterns.
    """
    
    class_config = {
        "extraction_rules": {
            "container": {
                "selector": ".product, .item, [data-product]"
            },
            "fields": {
                "title": {
                    "selector": ".product-title, .name, h1, h2",
                    "required": True
                },
                "price": {
                    "selector": ".price, .current-price, .sales-price",
                    "required": True,
                    "processor": "number"
                },
                "original_price": {
                    "selector": ".original-price, .was-price",
                    "processor": "number"
                },
                "description": {
                    "selector": ".description, .product-description, .content"
                },
                "image_url": {
                    "selector": "img",
                    "attr": "src",
                    "processor": "url_join"
                },
                "sku": {
                    "selector": ".sku, .product-sku, [data-sku]"
                },
                "brand": {
                    "selector": ".brand, .product-brand, [data-brand]"
                },
                "availability": {
                    "selector": ".availability, .stock, .in-stock"
                },
                "rating": {
                    "selector": ".rating, .stars, [data-rating]",
                    "processor": "number"
                }
            }
        },
        "navigation_rules": {
            "pagination": {
                "next_page_selector": ".next, .pagination-next, a[rel='next']"
            },
            "follow_links": {
                "selectors": [".product-link", "a[href*='/product/']"],
                "allowed_patterns": ["/product/", "/item/"]
            }
        }
    }


class NewsSpider(BaseSpider):
    """
    Specialized spider for news websites.
    Includes common news article extraction patterns.
    """
    
    class_config = {
        "extraction_rules": {
            "container": {
                "selector": "article, .post, .news-item, .story"
            },
            "fields": {
                "title": {
                    "selector": "h1, h2, .headline, .title",
                    "required": True
                },
                "content": {
                    "selector": ".content, .article-body, .post-content",
                    "required": True
                },
                "author": {
                    "selector": ".author, .byline, .writer"
                },
                "publish_date": {
                    "selector": ".date, .publish-date, time",
                    "attr": "datetime"
                },
                "summary": {
                    "selector": ".summary, .excerpt, .teaser"
                },
                "category": {
                    "selector": ".category, .section, .topic"
                },
                "tags": {
                    "selector": ".tags, .categories a"
                }
            }
        },
        "navigation_rules": {
            "pagination": {
                "next_page_selector": ".next, .pagination-next, a[rel='next']"
            },
            "follow_links": {
                "selectors": [".article-link", "a[href*='/article/']"],
                "allowed_patterns": ["/article/", "/news/", "/blog/"]
            }
        }
    }