# -*- coding: utf-8 -*-
import re
from typing import Dict, List, Tuple, Optional

# Mock imports for testing - replace with actual imports when dependencies are installed
try:
    from lxml import html
    from lxml.cssselect import CSSSelector
    HAS_LXML = True
except ImportError:
    HAS_LXML = False
    html = None
    CSSSelector = None

import requests


class SelectorDetector:
    """
    AI-powered selector detection for web scraping.
    Automatically detects CSS selectors for target elements and fields.
    Uses pattern matching, content analysis, and structural analysis.
    """
    
    def __init__(self):
        self.common_patterns = {
            'title': [
                r'h1', r'h2', r'\.title', r'\.headline', r'\.product-title',
                r'\.page-title', r'\.post-title', r'\.entry-title'
            ],
            'price': [
                r'\.price', r'\.current-price', r'\.sales-price',
                r'\.offer-price', r'\.cost', r'\.pricing', r'[itemprop="price"]'
            ],
            'description': [
                r'\.description', r'\.content', r'\.post-content',
                r'\.article-body', r'\.product-description', r'[itemprop="description"]'
            ],
            'image': [
                r'img', r'\.image', r'\.product-image', r'\.main-image',
                r'\.featured-image', r'[itemprop="image"]'
            ],
            'date': [
                r'\.date', r'\.time', r'\.published', r'\.post-date',
                r'\.article-date', r'time', r'[itemprop="datePublished"]'
            ],
            'author': [
                r'\.author', r'\.byline', r'\.post-author', r'\.article-author',
                r'[itemprop="author"]'
            ],
            'rating': [
                r'\.rating', r'\.stars', r'\.review-rating', r'[itemprop="ratingValue"]'
            ],
            'sku': [
                r'\.sku', r'\.product-sku', r'\.item-number', r'[itemprop="sku"]'
            ],
            'brand': [
                r'\.brand', r'\.product-brand', r'\.manufacturer', r'[itemprop="brand"]'
            ]
        }
        
        self.structural_indicators = {
            'product': ['product', 'item', 'goods', 'merchandise'],
            'article': ['article', 'post', 'story', 'news', 'blog'],
            'review': ['review', 'comment', 'rating', 'feedback'],
            'category': ['category', 'department', 'section', 'breadcrumb']
        }
    
    async def detect_selectors(self, response, target_fields: List[str]) -> Dict[str, str]:
        """
        Detect CSS selectors for target fields on a webpage.
        
        Args:
            response: Scrapy response object
            target_fields: List of field names to detect selectors for
            
        Returns:
            Dictionary mapping field names to CSS selectors
        """
        selectors = {}
        
        for field in target_fields:
            selector = await self._detect_selector_for_field(response, field)
            if selector:
                selectors[field] = selector
        
        return selectors
    
    async def _detect_selector_for_field(self, response, field: str) -> Optional[str]:
        """Detect selector for a specific field."""
        methods = [
            self._detect_by_patterns,
            self._detect_by_content_analysis,
            self._detect_by_structure,
            self._detect_by_frequency
        ]
        
        for method in methods:
            selector = method(response, field)
            if selector and self._validate_selector(response, selector, field):
                return selector
        
        return None
    
    def _detect_by_patterns(self, response, field: str) -> Optional[str]:
        """Detect selector using common CSS pattern matching."""
        if field not in self.common_patterns:
            return None
        
        patterns = self.common_patterns[field]
        
        # Mock implementation for testing
        if not HAS_LXML:
            return patterns[0] if patterns else None
        
        tree = html.fromstring(response.text)
        
        for pattern in patterns:
            try:
                selector = CSSSelector(pattern)
                elements = selector(tree)
                if elements and len(elements) > 0:
                    # Return the most specific matching pattern
                    return pattern
            except Exception:
                continue
        
        return None
    
    def _detect_by_content_analysis(self, response, field: str) -> Optional[str]:
        """Detect selector by analyzing content characteristics."""
        # Mock implementation for testing
        if not HAS_LXML:
            return None
        
        tree = html.fromstring(response.text)
        
        # Get all elements and analyze their content
        elements = tree.xpath('//*[text()]')  # Elements with text content
        
        for element in elements:
            text = element.text_content().strip()
            if not text:
                continue
            
            if self._matches_field_content(field, text, element.tag):
                # Generate CSS selector for this element
                selector = self._generate_selector_for_element(element)
                if selector:
                    return selector
        
        return None
    
    def _detect_by_structure(self, response, field: str) -> Optional[str]:
        """Detect selector by analyzing page structure and element relationships."""
        # Mock implementation for testing
        if not HAS_LXML:
            return None
        
        tree = html.fromstring(response.text)
        
        # Identify container elements based on structural indicators
        container_selectors = self._identify_containers(tree, field)
        
        for container_selector in container_selectors:
            # Look for target field within containers
            field_selector = self._find_field_in_container(tree, container_selector, field)
            if field_selector:
                return f"{container_selector} {field_selector}"
        
        return None
    
    def _detect_by_frequency(self, response, field: str) -> Optional[str]:
        """Detect selector based on element frequency and consistency."""
        # Mock implementation for testing
        if not HAS_LXML:
            return None
        
        tree = html.fromstring(response.text)
        
        # Get all potential candidate elements
        candidates = self._get_candidate_elements(tree, field)
        
        if not candidates:
            return None
        
        # Analyze frequency and consistency
        element_stats = {}
        
        for element in candidates:
            tag = element.tag
            classes = element.get('class', '').split()
            
            # Create selector candidates
            selector_candidates = [tag]
            for cls in classes:
                selector_candidates.append(f".{cls}")
                selector_candidates.append(f"{tag}.{cls}")
            
            for candidate in selector_candidates:
                if candidate not in element_stats:
                    element_stats[candidate] = 0
                element_stats[candidate] += 1
        
        # Find the most frequent valid selector
        for selector, count in sorted(element_stats.items(), key=lambda x: x[1], reverse=True):
            if count > 1 and self._validate_selector(response, selector, field):
                return selector
        
        return None
    
    def _matches_field_content(self, field: str, text: str, tag: str) -> bool:
        """Check if content matches expected patterns for a field."""
        field_patterns = {
            'title': lambda t: len(t) > 10 and len(t) < 200 and tag in ['h1', 'h2', 'h3'],
            'price': lambda t: bool(re.search(r'\$?\d+[,.]?\d*\.?\d{0,2}', t)),
            'date': lambda t: bool(re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', t)),
            'rating': lambda t: bool(re.search(r'[\d.]+/[\d.]+|\d+\.?\d*\s*(stars|rating)', t, re.I)),
            'sku': lambda t: bool(re.search(r'[A-Z0-9]{4,}-?[A-Z0-9]{4,}', t)),
        }
        
        if field in field_patterns:
            return field_patterns[field](text)
        
        return False
    
    def _generate_selector_for_element(self, element) -> Optional[str]:
        """Generate a CSS selector for a specific element."""
        tag = element.tag
        
        # Try to use class
        classes = element.get('class', '').split()
        if classes:
            # Use the most specific class
            for cls in classes:
                if len(cls) > 2:  # Avoid single-letter classes
                    return f"{tag}.{cls}"
        
        # Try to use ID
        element_id = element.get('id')
        if element_id:
            return f"#{element_id}"
        
        # Use tag with parent context if possible
        parent = element.getparent()
        if parent is not None:
            parent_tag = parent.tag
            parent_classes = parent.get('class', '').split()
            if parent_classes:
                return f"{parent_tag}.{parent_classes[0]} {tag}"
        
        return tag
    
    def _identify_containers(self, tree, field: str) -> List[str]:
        """Identify container elements that likely contain the target field."""
        containers = []
        
        # Look for structural indicators
        for indicator, keywords in self.structural_indicators.items():
            if field in ['title', 'price', 'description'] and indicator == 'product':
                # Search for product containers
                product_selectors = [
                    '.product', '.item', '.product-item', '.goods-item',
                    '[data-product]', '.product-card'
                ]
                containers.extend(product_selectors)
            
            elif field in ['title', 'content', 'date', 'author'] and indicator == 'article':
                # Search for article containers
                article_selectors = [
                    'article', '.post', '.article', '.story',
                    '.news-item', '.blog-post'
                ]
                containers.extend(article_selectors)
        
        # Test which containers exist on the page
        valid_containers = []
        for container in containers:
            try:
                if HAS_LXML:
                    selector = CSSSelector(container)
                    if selector(tree):
                        valid_containers.append(container)
            except:
                continue
        
        return valid_containers
    
    def _find_field_in_container(self, tree, container_selector: str, field: str) -> Optional[str]:
        """Find field selector within a container."""
        # Mock implementation for testing
        if not HAS_LXML:
            return None
        
        try:
            container_sel = CSSSelector(container_selector)
            containers = container_sel(tree)
            
            if not containers:
                return None
            
            # Analyze the first container
            container = containers[0]
            
            # Look for elements that match field patterns
            for element in container.iterdescendants():
                text = element.text_content().strip()
                if text and self._matches_field_content(field, text, element.tag):
                    return self._generate_selector_for_element(element)
        
        except Exception:
            pass
        
        return None
    
    def _get_candidate_elements(self, tree, field: str):
        """Get candidate elements for a field based on tag and attributes."""
        # Mock implementation for testing
        if not HAS_LXML:
            return []
        
        candidate_tags = {
            'title': ['h1', 'h2', 'h3', '.title', '.heading'],
            'price': ['.price', '.cost', '.value'],
            'description': ['p', 'div', 'span', '.content', '.description'],
            'image': ['img', '.image', '.photo'],
            'date': ['.date', 'time', '.timestamp'],
            'author': ['.author', '.byline', '.writer'],
        }
        
        if field not in candidate_tags:
            return []
        
        tags = candidate_tags[field]
        candidates = []
        
        for tag_pattern in tags:
            try:
                if tag_pattern.startswith('.'):
                    # Class selector
                    xpath = f"//*[contains(@class, '{tag_pattern[1:]}')]"
                else:
                    # Tag selector
                    xpath = f"//{tag_pattern}"
                
                elements = tree.xpath(xpath)
                candidates.extend(elements)
            except:
                continue
        
        return candidates
    
    def _validate_selector(self, response, selector: str, field: str) -> bool:
        """Validate that a selector correctly extracts the target field."""
        # Mock implementation for testing
        if not HAS_LXML:
            return True
        
        try:
            elements = response.css(selector)
            
            if not elements:
                return False
            
            # Check if selector produces reasonable results
            for element in elements[:3]:  # Check first few elements
                extracted = element.css('::text').get('').strip()
                
                if not extracted:
                    continue
                
                # Basic validation based on field type
                if field == 'price' and not self._is_valid_price(extracted):
                    return False
                elif field == 'date' and not self._is_valid_date(extracted):
                    return False
                elif field == 'rating' and not self._is_valid_rating(extracted):
                    return False
            
            return len(elements) > 0
            
        except Exception:
            return False
    
    def _is_valid_price(self, text: str) -> bool:
        """Validate if text looks like a price."""
        return bool(re.search(r'\$?\d+[,.]?\d*\.?\d{0,2}', text))
    
    def _is_valid_date(self, text: str) -> bool:
        """Validate if text looks like a date."""
        date_patterns = [
            r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}',
            r'\d{4}-\d{2}-\d{2}',
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}'
        ]
        return any(re.search(pattern, text) for pattern in date_patterns)
    
    def _is_valid_rating(self, text: str) -> bool:
        """Validate if text looks like a rating."""
        return bool(re.search(r'[\d.]+/[\d.]+|\d+\.?\d*\s*(stars?|ratings?)', text, re.I))
    
    def analyze_page_structure(self, response) -> Dict[str, any]:
        """
        Analyze the overall structure of a webpage.
        
        Returns:
            Dictionary with structural analysis results
        """
        # Mock implementation for testing
        if not HAS_LXML:
            return {
                'container_elements': [],
                'repeating_patterns': [],
                'content_density': {},
                'semantic_markers': []
            }
        
        tree = html.fromstring(response.text)
        
        analysis = {
            'container_elements': self._find_containers(tree),
            'repeating_patterns': self._find_repeating_patterns(tree),
            'content_density': self._analyze_content_density(tree),
            'semantic_markers': self._find_semantic_markers(tree)
        }
        
        return analysis
    
    def _find_containers(self, tree) -> List[str]:
        """Find container elements on the page."""
        containers = []
        container_selectors = [
            '.container', '.wrapper', '.main', '.content',
            '.grid', '.list', '.items', '.products'
        ]
        
        for selector in container_selectors:
            try:
                if HAS_LXML:
                    css_sel = CSSSelector(selector)
                    if css_sel(tree):
                        containers.append(selector)
            except:
                continue
        
        return containers
    
    def _find_repeating_patterns(self, tree) -> List[Dict]:
        """Find repeating structural patterns on the page."""
        # Mock implementation for testing
        if not HAS_LXML:
            return []
        
        patterns = []
        
        # Look for elements with similar structure
        elements_by_tag = {}
        for element in tree.iter():
            if element.tag not in elements_by_tag:
                elements_by_tag[element.tag] = []
            elements_by_tag[element.tag].append(element)
        
        for tag, elements in elements_by_tag.items():
            if len(elements) > 3:  # At least 3 similar elements
                # Analyze class patterns
                class_patterns = {}
                for element in elements:
                    classes = element.get('class', '').split()
                    for cls in classes:
                        if cls not in class_patterns:
                            class_patterns[cls] = 0
                        class_patterns[cls] += 1
                
                # Find common classes
                common_classes = [cls for cls, count in class_patterns.items() if count > 1]
                if common_classes:
                    patterns.append({
                        'tag': tag,
                        'count': len(elements),
                        'common_classes': common_classes,
                        'selector': f"{tag}.{common_classes[0]}" if common_classes else tag
                    })
        
        return patterns
    
    def _analyze_content_density(self, tree) -> Dict[str, any]:
        """Analyze content density and distribution."""
        # Mock implementation for testing
        if not HAS_LXML:
            return {
                'total_text_elements': 0,
                'total_text_length': 0,
                'average_text_per_element': 0
            }
        
        text_elements = tree.xpath('//*[text()]')
        total_text_length = sum(len(element.text_content().strip()) for element in text_elements)
        
        return {
            'total_text_elements': len(text_elements),
            'total_text_length': total_text_length,
            'average_text_per_element': total_text_length / max(len(text_elements), 1)
        }
    
    def _find_semantic_markers(self, tree) -> List[str]:
        """Find semantic HTML markers."""
        # Mock implementation for testing
        if not HAS_LXML:
            return []
        
        semantic_elements = [
            'article', 'section', 'nav', 'aside', 'header', 'footer',
            'main', 'figure', 'figcaption', 'time', 'mark'
        ]
        
        markers = []
        for element in semantic_elements:
            if tree.find(f'.//{element}') is not None:
                markers.append(element)
        
        return markers
