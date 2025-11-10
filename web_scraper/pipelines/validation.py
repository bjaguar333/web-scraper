# -*- coding: utf-8 -*-
import re
import json
from typing import Dict, Any, List, Optional
from scrapy import signals
from scrapy.exceptions import DropItem
import jsonschema
from jsonschema import validate


class DataValidationPipeline:
    """
    Data validation pipeline for scraped items.
    Validates data against schemas, checks data quality, and ensures consistency.
    """
    
    def __init__(self):
        self.validation_schemas = {}
        self.validation_stats = {
            'items_processed': 0,
            'items_validated': 0,
            'items_failed': 0,
            'validation_errors': {}
        }
    
    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        crawler.signals.connect(pipeline.spider_opened, signals.spider_opened)
        crawler.signals.connect(pipeline.spider_closed, signals.spider_closed)
        return pipeline
    
    def spider_opened(self, spider):
        spider.logger.info('DataValidationPipeline opened')
        # Load validation schemas from spider configuration
        self._load_validation_schemas(spider)
    
    def spider_closed(self, spider):
        spider.logger.info('DataValidationPipeline closed')
        spider.logger.info(f'Validation statistics: {json.dumps(self.validation_stats, indent=2)}')
    
    def process_item(self, item, spider):
        """Process and validate each scraped item."""
        self.validation_stats['items_processed'] += 1
        
        try:
            # Validate item structure
            self._validate_item_structure(item)
            
            # Validate field values
            self._validate_field_values(item)
            
            # Custom validation based on item type
            self._validate_by_item_type(item)
            
            self.validation_stats['items_validated'] += 1
            return item
            
        except ValidationError as e:
            self.validation_stats['items_failed'] += 1
            error_type = type(e).__name__
            self.validation_stats['validation_errors'][error_type] = \
                self.validation_stats['validation_errors'].get(error_type, 0) + 1
            
            spider.logger.warning(f"Validation failed for item: {e}")
            raise DropItem(f"Validation failed: {e}")
    
    def _load_validation_schemas(self, spider):
        """Load validation schemas from spider configuration."""
        if hasattr(spider, 'validation_schemas'):
            self.validation_schemas = spider.validation_schemas
        else:
            # Default schemas for common item types
            self.validation_schemas = {
                'product': self._get_product_schema(),
                'article': self._get_article_schema(),
                'review': self._get_review_schema(),
                'generic': self._get_generic_schema(),
            }
    
    def _validate_item_structure(self, item):
        """Validate the overall structure of the item."""
        if not item:
            raise ValidationError("Item is empty or None")
        
        if not isinstance(item, dict):
            raise ValidationError("Item must be a dictionary")
        
        if len(item) == 0:
            raise ValidationError("Item contains no data")
    
    def _validate_field_values(self, item):
        """Validate individual field values in the item."""
        for field_name, field_value in item.items():
            if field_value is not None:
                self._validate_field(field_name, field_value, item)
    
    def _validate_field(self, field_name: str, field_value: Any, item: Dict):
        """Validate a specific field based on its name and value."""
        validation_rules = self._get_validation_rules(field_name)
        
        for rule_name, rule_func in validation_rules.items():
            if not rule_func(field_value, item):
                raise ValidationError(f"Field '{field_name}' failed {rule_name} validation: {field_value}")
    
    def _get_validation_rules(self, field_name: str) -> Dict[str, callable]:
        """Get validation rules for a specific field name."""
        common_rules = {
            'required': lambda v, i: v is not None and v != '',
            'non_empty': lambda v, i: str(v).strip() != '',
            'not_null': lambda v, i: v is not None,
        }
        
        field_specific_rules = {
            'title': {
                'min_length': lambda v, i: len(str(v)) >= 3,
                'max_length': lambda v, i: len(str(v)) <= 500,
                'not_number_only': lambda v, i: not str(v).strip().isdigit(),
            },
            'price': {
                'numeric': lambda v, i: self._is_numeric(v),
                'positive': lambda v, i: float(v) >= 0 if self._is_numeric(v) else False,
            },
            'url': {
                'url_format': lambda v, i: self._is_valid_url(v),
            },
            'date': {
                'date_format': lambda v, i: self._is_valid_date(v),
            },
            'email': {
                'email_format': lambda v, i: self._is_valid_email(v),
            },
            'rating': {
                'numeric': lambda v, i: self._is_numeric(v),
                'range': lambda v, i: 0 <= float(v) <= 5 if self._is_numeric(v) else False,
            },
            'sku': {
                'not_empty': lambda v, i: str(v).strip() != '',
                'pattern': lambda v, i: bool(re.match(r'^[A-Z0-9\-_]+$', str(v))),
            },
        }
        
        rules = common_rules.copy()
        rules.update(field_specific_rules.get(field_name, {}))
        
        return rules
    
    def _validate_by_item_type(self, item):
        """Perform item-type specific validation."""
        item_type = item.get('type', 'generic')
        schema = self.validation_schemas.get(item_type, self.validation_schemas['generic'])
        
        if schema:
            try:
                validate(instance=item, schema=schema)
            except jsonschema.ValidationError as e:
                raise ValidationError(f"Schema validation failed: {e.message}")
    
    def _is_numeric(self, value) -> bool:
        """Check if value is numeric."""
        try:
            float(value)
            return True
        except (ValueError, TypeError):
            return False
    
    def _is_valid_url(self, value) -> bool:
        """Check if value is a valid URL."""
        url_pattern = re.compile(
            r'^(https?|ftp)://'  # http://, https://, or ftp://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'  # domain...
            r'localhost|'  # localhost...
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
            r'(?::\d+)?'  # optional port
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        
        return bool(url_pattern.match(str(value)))
    
    def _is_valid_date(self, value) -> bool:
        """Check if value is a valid date string."""
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
            r'\d{2}-\d{2}-\d{4}',  # DD-MM-YYYY
        ]
        
        return any(re.match(pattern, str(value)) for pattern in date_patterns)
    
    def _is_valid_email(self, value) -> bool:
        """Check if value is a valid email address."""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(email_pattern, str(value)))
    
    def _get_product_schema(self) -> Dict:
        """Get JSON schema for product items."""
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string", "minLength": 1},
                "price": {"type": "number", "minimum": 0},
                "currency": {"type": "string", "minLength": 3, "maxLength": 3},
                "url": {"type": "string", "format": "uri"},
                "sku": {"type": "string", "minLength": 1},
                "description": {"type": "string"},
                "image_urls": {
                    "type": "array",
                    "items": {"type": "string", "format": "uri"}
                },
                "category": {"type": "string"},
                "brand": {"type": "string"},
                "availability": {"type": "string"},
                "rating": {"type": "number", "minimum": 0, "maximum": 5},
            },
            "required": ["title", "price", "url"]
        }
    
    def _get_article_schema(self) -> Dict:
        """Get JSON schema for article items."""
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string", "minLength": 1},
                "content": {"type": "string", "minLength": 10},
                "author": {"type": "string"},
                "publish_date": {"type": "string"},
                "url": {"type": "string", "format": "uri"},
                "summary": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title", "content", "url"]
        }
    
    def _get_review_schema(self) -> Dict:
        """Get JSON schema for review items."""
        return {
            "type": "object",
            "properties": {
                "product_id": {"type": "string", "minLength": 1},
                "reviewer": {"type": "string"},
                "rating": {"type": "number", "minimum": 1, "maximum": 5},
                "title": {"type": "string"},
                "content": {"type": "string", "minLength": 10},
                "date": {"type": "string"},
                "verified": {"type": "boolean"},
            },
            "required": ["product_id", "rating", "content"]
        }
    
    def _get_generic_schema(self) -> Dict:
        """Get JSON schema for generic items."""
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
                "url": {"type": "string", "format": "uri"},
            },
            "required": ["title", "url"]
        }
    
    def clean_field_value(self, field_name: str, field_value: Any) -> Any:
        """Clean and normalize field values."""
        cleaners = {
            'title': lambda v: str(v).strip(),
            'price': lambda v: self._clean_price(v),
            'date': lambda v: self._clean_date(v),
            'description': lambda v: self._clean_text(v),
            'content': lambda v: self._clean_text(v),
            'sku': lambda v: str(v).strip().upper(),
            'url': lambda v: self._clean_url(v),
        }
        
        cleaner = cleaners.get(field_name, lambda v: v)
        return cleaner(field_value)
    
    def _clean_price(self, value) -> float:
        """Clean and convert price values."""
        if value is None:
            return None
        
        try:
            # Remove currency symbols and extra spaces
            cleaned = re.sub(r'[^\d.,]', '', str(value))
            
            # Handle different decimal separators
            if ',' in cleaned and '.' in cleaned:
                # European format: 1.234,56
                cleaned = cleaned.replace('.', '').replace(',', '.')
            elif ',' in cleaned:
                # Some European formats use comma as decimal
                if cleaned.count(',') == 1 and len(cleaned.split(',')[1]) <= 2:
                    cleaned = cleaned.replace(',', '.')
                else:
                    cleaned = cleaned.replace(',', '')
            
            return float(cleaned)
        except (ValueError, TypeError):
            return None
    
    def _clean_date(self, value) -> str:
        """Clean and standardize date values."""
        if value is None:
            return None
        
        # Basic date cleaning - could be enhanced with date parsing
        return str(value).strip()
    
    def _clean_text(self, value) -> str:
        """Clean text by removing extra whitespace and normalizing."""
        if value is None:
            return None
        
        cleaned = re.sub(r'\s+', ' ', str(value)).strip()
        return cleaned
    
    def _clean_url(self, value) -> str:
        """Clean URL by ensuring proper formatting."""
        if value is None:
            return None
        
        url = str(value).strip()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        return url


class ValidationError(Exception):
    """Custom exception for validation errors."""
    pass