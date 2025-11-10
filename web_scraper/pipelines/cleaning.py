# -*- coding: utf-8 -*-
import re
import html
from typing import Dict, Any, List, Optional
from scrapy import signals
from scrapy.exceptions import DropItem
import pandas as pd
from bs4 import BeautifulSoup

class DataCleaningPipeline:
    """
    Advanced data cleaning pipeline for scraped items.
    Performs comprehensive cleaning, normalization, and enrichment of scraped data.
    """
    
    def __init__(self):
        self.cleaning_stats = {
            'items_processed': 0,
            'items_cleaned': 0,
            'transformations_applied': 0,
            'cleaning_errors': 0
        }
        
        # Pre-compiled regex patterns for efficiency
        self.patterns = {
            'extra_whitespace': re.compile(r'\s+'),
            'html_tags': re.compile(r'<[^>]+>'),
            'multiple_spaces': re.compile(r' +'),
            'newlines': re.compile(r'\n+'),
            'price_cleanup': re.compile(r'[^\d.,]'),
            'url_protocol': re.compile(r'^(https?://)'),
        }
    
    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        crawler.signals.connect(pipeline.spider_opened, signals.spider_opened)
        crawler.signals.connect(pipeline.spider_closed, signals.spider_closed)
        return pipeline
    
    def spider_opened(self, spider):
        spider.logger.info('DataCleaningPipeline opened')
    
    def spider_closed(self, spider):
        spider.logger.info('DataCleaningPipeline closed')
        spider.logger.info(f'Cleaning statistics: {self.cleaning_stats}')
    
    def process_item(self, item, spider):
        """Process and clean each scraped item."""
        self.cleaning_stats['items_processed'] += 1
        
        try:
            cleaned_item = self._clean_item(item, spider)
            self.cleaning_stats['items_cleaned'] += 1
            return cleaned_item
            
        except Exception as e:
            self.cleaning_stats['cleaning_errors'] += 1
            spider.logger.error(f"Cleaning failed for item: {e}")
            raise DropItem(f"Cleaning failed: {e}")
    
    def _clean_item(self, item: Dict, spider) -> Dict:
        """Apply comprehensive cleaning to an item."""
        cleaned_item = {}
        
        for field_name, field_value in item.items():
            if field_value is not None:
                cleaned_value = self._clean_field(field_name, field_value, item, spider)
                cleaned_item[field_name] = cleaned_value
        
        # Apply item-level cleaning
        cleaned_item = self._apply_item_level_cleaning(cleaned_item, spider)
        
        return cleaned_item
    
    def _clean_field(self, field_name: str, field_value: Any, item: Dict, spider) -> Any:
        """Clean a specific field based on its type and content."""
        cleaning_functions = {
            'text': self._clean_text_field,
            'numeric': self._clean_numeric_field,
            'url': self._clean_url_field,
            'date': self._clean_date_field,
            'html': self._clean_html_field,
            'price': self._clean_price_field,
            'list': self._clean_list_field,
            'boolean': self._clean_boolean_field,
        }
        
        field_type = self._determine_field_type(field_name, field_value)
        cleaner = cleaning_functions.get(field_type, self._clean_generic_field)
        
        cleaned_value = cleaner(field_value, field_name, item)
        if cleaned_value != field_value:
            self.cleaning_stats['transformations_applied'] += 1
        
        return cleaned_value
    
    def _determine_field_type(self, field_name: str, field_value: Any) -> str:
        """Determine the type of field for appropriate cleaning."""
        field_name_lower = field_name.lower()
        
        # Text fields
        if any(keyword in field_name_lower for keyword in [
            'title', 'name', 'description', 'content', 'summary', 'text'
        ]):
            return 'text'
        
        # Numeric fields
        elif any(keyword in field_name_lower for keyword in [
            'price', 'cost', 'amount', 'quantity', 'rating', 'score'
        ]):
            return 'numeric'
        
        # URL fields
        elif any(keyword in field_name_lower for keyword in [
            'url', 'link', 'href', 'image', 'photo'
        ]):
            return 'url'
        
        # Date fields
        elif any(keyword in field_name_lower for keyword in [
            'date', 'time', 'published', 'created', 'updated'
        ]):
            return 'date'
        
        # HTML fields
        elif any(keyword in field_name_lower for keyword in [
            'html', 'markup'
        ]):
            return 'html'
        
        # List fields
        elif isinstance(field_value, (list, tuple)):
            return 'list'
        
        # Boolean fields
        elif isinstance(field_value, bool):
            return 'boolean'
        
        # Auto-detect based on value
        elif isinstance(field_value, (int, float)):
            return 'numeric'
        elif isinstance(field_value, str):
            if field_value.startswith(('http://', 'https://')):
                return 'url'
            elif re.match(r'^\d+([.,]\d+)?$', str(field_value)):
                return 'numeric'
        
        return 'generic'
    
    def _clean_text_field(self, value: Any, field_name: str, item: Dict) -> str:
        """Clean text fields by removing extra whitespace, HTML, etc."""
        if value is None:
            return None
        
        text = str(value)
        
        # Remove HTML entities
        text = html.unescape(text)
        
        # Remove HTML tags
        text = self.patterns['html_tags'].sub(' ', text)
        
        # Normalize whitespace
        text = self.patterns['extra_whitespace'].sub(' ', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        # Capitalize titles if appropriate
        if 'title' in field_name.lower() and text:
            text = self._capitalize_title(text)
        
        return text if text else None
    
    def _clean_numeric_field(self, value: Any, field_name: str, item: Dict) -> Optional[float]:
        """Clean numeric fields by converting to appropriate format."""
        if value is None:
            return None
        
        try:
            # Handle string representations
            if isinstance(value, str):
                # Remove non-numeric characters except decimal points and commas
                cleaned = re.sub(r'[^\d.,-]', '', value)
                
                # Handle different decimal separators
                if ',' in cleaned and '.' in cleaned:
                    # European format: 1.234,56
                    cleaned = cleaned.replace('.', '').replace(',', '.')
                elif ',' in cleaned:
                    # Check if comma is used as decimal separator
                    parts = cleaned.split(',')
                    if len(parts) == 2 and len(parts[1]) <= 2:
                        cleaned = cleaned.replace(',', '.')
                    else:
                        cleaned = cleaned.replace(',', '')
                
                numeric_value = float(cleaned)
            else:
                numeric_value = float(value)
            
            # Apply field-specific constraints
            if 'rating' in field_name.lower():
                numeric_value = max(0, min(5, numeric_value))  # Clamp to 0-5 range
            elif 'price' in field_name.lower() or 'cost' in field_name.lower():
                numeric_value = max(0, numeric_value)  # Ensure non-negative
            
            return numeric_value
            
        except (ValueError, TypeError):
            return None
    
    def _clean_url_field(self, value: Any, field_name: str, item: Dict) -> Optional[str]:
        """Clean URL fields by ensuring proper formatting."""
        if value is None:
            return None
        
        url = str(value).strip()
        
        # Remove extra whitespace
        url = self.patterns['extra_whitespace'].sub('', url)
        
        # Ensure protocol
        if not self.patterns['url_protocol'].match(url):
            # Try to determine protocol from context
            if 'image' in field_name.lower():
                url = 'https:' + url if url.startswith('//') else url
            else:
                url = 'https://' + url
        
        # Remove URL fragments and parameters if needed
        if 'image' in field_name.lower():
            # For images, keep the basic URL
            url = url.split('?')[0].split('#')[0]
        
        return url
    
    def _clean_date_field(self, value: Any, field_name: str, item: Dict) -> Optional[str]:
        """Clean and standardize date fields."""
        if value is None:
            return None
        
        date_str = str(value).strip()
        
        # Basic cleaning
        date_str = self.patterns['extra_whitespace'].sub(' ', date_str)
        
        # Try to parse and standardize date format
        try:
            # This could be enhanced with dateutil parser
            parsed_date = pd.to_datetime(date_str, errors='coerce')
            if not pd.isna(parsed_date):
                return parsed_date.strftime('%Y-%m-%d %H:%M:%S')
        except:
            pass
        
        return date_str if date_str else None
    
    def _clean_html_field(self, value: Any, field_name: str, item: Dict) -> Optional[str]:
        """Clean HTML fields by removing unwanted tags and attributes."""
        if value is None:
            return None
        
        try:
            soup = BeautifulSoup(str(value), 'html.parser')
            
            # Remove script and style tags
            for tag in soup(['script', 'style', 'meta', 'link']):
                tag.decompose()
            
            # Remove unwanted attributes
            for tag in soup.find_all(True):
                # Keep only essential attributes
                allowed_attrs = ['href', 'src', 'alt', 'title']
                tag.attrs = {k: v for k, v in tag.attrs.items() if k in allowed_attrs}
            
            cleaned_html = str(soup)
            return cleaned_html if cleaned_html.strip() else None
            
        except Exception:
            # Fallback: remove all HTML tags
            return self.patterns['html_tags'].sub(' ', str(value)).strip()
    
    def _clean_price_field(self, value: Any, field_name: str, item: Dict) -> Optional[float]:
        """Specialized cleaning for price fields."""
        # Use numeric cleaning but with currency-specific logic
        cleaned = self._clean_numeric_field(value, field_name, item)
        
        if cleaned is not None and 'original' not in field_name.lower():
            # Ensure prices are reasonable (cap at 1 million)
            cleaned = min(cleaned, 1000000)
        
        return cleaned
    
    def _clean_list_field(self, value: Any, field_name: str, item: Dict) -> List:
        """Clean list fields by ensuring proper format and removing duplicates."""
        if not isinstance(value, (list, tuple)):
            # Convert single values to list
            return [value] if value is not None else []
        
        cleaned_list = []
        for item in value:
            if item is not None and item != '':
                # Clean individual list items
                cleaned_item = self._clean_field(field_name, item, {}, None)
                if cleaned_item is not None:
                    cleaned_list.append(cleaned_item)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_list = []
        for item in cleaned_list:
            if item not in seen:
                seen.add(item)
                unique_list.append(item)
        
        return unique_list
    
    def _clean_boolean_field(self, value: Any, field_name: str, item: Dict) -> bool:
        """Clean boolean fields by converting from various representations."""
        if isinstance(value, bool):
            return value
        
        text_value = str(value).lower().strip()
        
        true_values = ['true', 'yes', '1', 'on', 'available', 'in stock']
        false_values = ['false', 'no', '0', 'off', 'unavailable', 'out of stock']
        
        if text_value in true_values:
            return True
        elif text_value in false_values:
            return False
        else:
            # Default to False for uncertain values
            return False
    
    def _clean_generic_field(self, value: Any, field_name: str, item: Dict) -> Any:
        """Generic cleaning for fields without specific type."""
        if value is None:
            return None
        
        if isinstance(value, str):
            return self._clean_text_field(value, field_name, item)
        elif isinstance(value, (int, float)):
            return self._clean_numeric_field(value, field_name, item)
        else:
            return value
    
    def _capitalize_title(self, text: str) -> str:
        """Intelligently capitalize title text."""
        # Words that should not be capitalized (unless first/last word)
        lowercase_words = {
            'a', 'an', 'the', 'and', 'but', 'or', 'for', 'nor', 'on', 'at', 'to',
            'from', 'by', 'in', 'of', 'with', 'as', 'is'
        }
        
        words = text.split()
        capitalized_words = []
        
        for i, word in enumerate(words):
            if i == 0 or i == len(words) - 1 or word.lower() not in lowercase_words:
                capitalized_words.append(word.capitalize())
            else:
                capitalized_words.append(word.lower())
        
        return ' '.join(capitalized_words)
    
    def _apply_item_level_cleaning(self, item: Dict, spider) -> Dict:
        """Apply cleaning operations that consider the entire item."""
        cleaned_item = item.copy()
        
        # Ensure consistency between related fields
        if 'price' in cleaned_item and 'original_price' in cleaned_item:
            price = cleaned_item['price']
            original_price = cleaned_item['original_price']
            
            if price and original_price and price > original_price:
                # Swap if current price is higher than original (shouldn't happen)
                cleaned_item['price'], cleaned_item['original_price'] = original_price, price
        
        # Generate missing fields from existing data
        if 'title' in cleaned_item and 'description' not in cleaned_item:
            # Use first 100 chars of title as description if missing
            title = cleaned_item['title']
            if title and len(title) > 10:
                cleaned_item['description'] = title[:100] + '...'
        
        # Normalize category hierarchies
        if 'categories' in cleaned_item and isinstance(cleaned_item['categories'], list):
            cleaned_item['categories'] = [
                self._normalize_category(cat) for cat in cleaned_item['categories']
            ]
        
        # Calculate derived fields
        if 'price' in cleaned_item and 'original_price' in cleaned_item:
            price = cleaned_item['price']
            original_price = cleaned_item['original_price']
            
            if price and original_price and original_price > price:
                discount = ((original_price - price) / original_price) * 100
                cleaned_item['discount_percentage'] = round(discount, 2)
        
        return cleaned_item
    
    def _normalize_category(self, category: str) -> str:
        """Normalize category names."""
        if not category:
            return category
        
        # Remove extra whitespace
        category = self.patterns['extra_whitespace'].sub(' ', category.strip())
        
        # Standardize case (Title Case for categories)
        category = category.title()
        
        # Replace common variations
        replacements = {
            '&': 'and',
            '+': 'and',
            '/': ' / ',
        }
        
        for old, new in replacements.items():
            category = category.replace(old, new)
        
        return category
    
    def enrich_item(self, item: Dict, spider) -> Dict:
        """Enrich item with additional derived data."""
        enriched_item = item.copy()
        
        # Add scraping metadata
        enriched_item['_scraped_timestamp'] = pd.Timestamp.now().isoformat()
        enriched_item['_spider_name'] = spider.name
        
        # Add content quality scores
        if 'title' in enriched_item and 'description' in enriched_item:
            title_len = len(str(enriched_item.get('title', '')))
            desc_len = len(str(enriched_item.get('description', '')))
            enriched_item['_content_score'] = min(100, title_len + desc_len // 10)
        
        # Add data completeness score
        filled_fields = sum(1 for v in enriched_item.values() if v not in [None, ''])
        total_fields = len(enriched_item)
        enriched_item['_completeness_score'] = round((filled_fields / total_fields) * 100, 2)
        
        return enriched_item
    
    def validate_cleaned_item(self, item: Dict) -> bool:
        """Validate that cleaning produced reasonable results."""
        if not item:
            return False
        
        # Check for essential fields
        essential_fields = ['title', 'url']
        if not any(field in item for field in essential_fields):
            return False
        
        # Check field lengths
        for field_name, value in item.items():
            if isinstance(value, str) and len(value) > 10000:
                return False  # Suspiciously long field
        
        return True