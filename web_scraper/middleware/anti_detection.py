# -*- coding: utf-8 -*-
import random
import time
from typing import Dict, Any, Optional
from scrapy import signals
from scrapy.downloadermiddlewares.useragent import UserAgentMiddleware
from fake_useragent import UserAgent
import requests
from urllib.parse import urlparse


class AntiDetectionMiddleware:
    """
    Advanced anti-detection middleware for web scraping.
    Implements multiple techniques to avoid being blocked:
    - User agent rotation
    - IP rotation via proxies
    - Request fingerprinting prevention
    - Behavioral pattern randomization
    - Header manipulation
    """
    
    def __init__(self, crawler):
        self.crawler = crawler
        self.settings = crawler.settings
        self.ua = UserAgent()
        
        # Proxy management
        self.proxy_list = self.settings.get('ROTATING_PROXY_LIST', [])
        self.current_proxy_index = 0
        
        # Behavioral patterns
        self.request_delays = []
        self.consecutive_requests = 0
        
        # Fingerprint prevention
        self.browser_features = self._generate_browser_features()
    
    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls(crawler)
        crawler.signals.connect(middleware.spider_opened, signals.spider_opened)
        crawler.signals.connect(middleware.spider_closed, signals.spider_closed)
        return middleware
    
    def spider_opened(self, spider):
        spider.logger.info('AntiDetectionMiddleware opened')
    
    def spider_closed(self, spider):
        spider.logger.info('AntiDetectionMiddleware closed')
    
    def process_request(self, request, spider):
        """
        Process each request to add anti-detection features.
        """
        # Randomize user agent if enabled
        if self.settings.getbool('USER_AGENT_ROTATION', True):
            request.headers['User-Agent'] = self._get_random_user_agent()
        
        # Add proxy if enabled
        if self.settings.getbool('PROXY_ROTATION', False) and self.proxy_list:
            request.meta['proxy'] = self._get_next_proxy()
        
        # Add browser fingerprint prevention
        if self.settings.getbool('BROWSER_FINGERPRINTING', True):
            self._add_browser_headers(request)
        
        # Add request throttling
        if self.settings.getbool('REQUEST_THROTTLING', True):
            self._apply_request_throttling(spider)
        
        # Add referrer header
        self._add_referrer_header(request)
        
        # Add accept headers
        self._add_accept_headers(request)
        
        # Add cache control headers
        self._add_cache_headers(request)
        
        return None
    
    def process_response(self, request, response, spider):
        """
        Process responses to detect blocking and implement countermeasures.
        """
        if self._is_blocked(response):
            spider.logger.warning(f"Potential blocking detected for {response.url}")
            
            # Implement blocking response strategies
            return self._handle_blocking(request, response, spider)
        
        # Update behavioral patterns
        self._update_behavioral_patterns()
        
        return response
    
    def process_exception(self, request, exception, spider):
        """
        Handle exceptions related to anti-detection.
        """
        if 'proxy' in request.meta:
            spider.logger.warning(f"Proxy error: {exception}")
            # Mark proxy as potentially bad
            self._mark_proxy_failed(request.meta['proxy'])
        
        return None
    
    def _get_random_user_agent(self) -> str:
        """Get a random user agent from multiple sources."""
        try:
            return self.ua.random
        except:
            # Fallback user agents
            fallback_agents = [
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            ]
            return random.choice(fallback_agents)
    
    def _get_next_proxy(self) -> str:
        """Get the next proxy from the rotation list."""
        if not self.proxy_list:
            return None
        
        proxy = self.proxy_list[self.current_proxy_index]
        self.current_proxy_index = (self.current_proxy_index + 1) % len(self.proxy_list)
        
        return proxy
    
    def _mark_proxy_failed(self, proxy: str):
        """Mark a proxy as failed and potentially remove it from rotation."""
        # Simple implementation - could be enhanced with proxy health checking
        spider.logger.warning(f"Marking proxy as potentially failed: {proxy}")
    
    def _add_browser_headers(self, request):
        """Add headers to mimic real browser behavior."""
        browser_headers = {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
        }
        
        for header, value in browser_headers.items():
            if header not in request.headers:
                request.headers[header] = value
    
    def _add_referrer_header(self, request):
        """Add realistic referrer header."""
        # Only add referrer for subsequent requests, not start URLs
        if hasattr(request, 'referer') and request.referer:
            request.headers['Referer'] = request.referer
        else:
            # Generate a plausible referrer based on the domain
            parsed = urlparse(request.url)
            domain_parts = parsed.netloc.split('.')
            if len(domain_parts) > 1:
                main_domain = '.'.join(domain_parts[-2:])
                request.headers['Referer'] = f'https://www.google.com/search?q=site:{main_domain}'
    
    def _add_accept_headers(self, request):
        """Add accept headers for different content types."""
        content_types = {
            'html': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'image': 'image/webp,image/apng,image/*,*/*;q=0.8',
            'script': 'application/javascript,application/ecmascript,application/x-ecmascript,*/*;q=0.8',
            'stylesheet': 'text/css,*/*;q=0.1',
        }
        
        # Set appropriate accept header based on request type
        if any(ext in request.url for ext in ['.css', '.stylesheet']):
            request.headers['Accept'] = content_types['stylesheet']
        elif any(ext in request.url for ext in ['.js', '.javascript']):
            request.headers['Accept'] = content_types['script']
        elif any(ext in request.url for ext in ['.jpg', '.png', '.gif', '.webp']):
            request.headers['Accept'] = content_types['image']
        else:
            request.headers['Accept'] = content_types['html']
    
    def _add_cache_headers(self, request):
        """Add cache control headers."""
        cache_headers = {
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
        }
        
        for header, value in cache_headers.items():
            if header not in request.headers:
                request.headers[header] = value
    
    def _apply_request_throttling(self, spider):
        """Apply randomized request throttling to mimic human behavior."""
        current_time = time.time()
        
        if self.request_delays:
            last_request_time = self.request_delays[-1]
            time_since_last = current_time - last_request_time
            
            # Increase delay after consecutive requests
            base_delay = self.settings.getfloat('DOWNLOAD_DELAY', 2.0)
            if self.consecutive_requests > 5:
                additional_delay = random.uniform(0.5, 3.0)
                time.sleep(additional_delay)
            
            # Random small delay between requests
            small_delay = random.uniform(0.1, 0.5)
            time.sleep(small_delay)
        
        self.request_delays.append(current_time)
        self.consecutive_requests += 1
        
        # Reset counter if enough time has passed
        if len(self.request_delays) > 10:
            if current_time - self.request_delays[0] > 60:  # 1 minute window
                self.request_delays = self.request_delays[-5:]
                self.consecutive_requests = min(self.consecutive_requests, 5)
    
    def _update_behavioral_patterns(self):
        """Update behavioral patterns for more realistic scraping."""
        # Occasionally reset patterns to avoid detection
        if random.random() < 0.1:  # 10% chance to reset
            self.consecutive_requests = max(0, self.consecutive_requests - 2)
    
    def _is_blocked(self, response) -> bool:
        """Detect if the request was blocked by the website."""
        blocking_indicators = [
            # HTTP status codes
            response.status in [403, 429, 503],
            
            # Common blocking pages
            'access denied' in response.text.lower(),
            'blocked' in response.text.lower(),
            'captcha' in response.text.lower(),
            'cloudflare' in response.text.lower(),
            
            # Size-based detection (blocking pages are often small)
            len(response.text) < 1000 and 'html' in response.headers.get('Content-Type', '').lower(),
            
            # Redirect to blocking page
            response.url != response.request.url and any(
                indicator in response.url for indicator in ['block', 'captcha', 'verify']
            ),
        ]
        
        return any(blocking_indicators)
    
    def _handle_blocking(self, request, response, spider):
        """Handle detected blocking with various strategies."""
        strategies = [
            self._strategy_change_user_agent,
            self._strategy_switch_proxy,
            self._strategy_add_delay,
            self._strategy_rotate_ip,
        ]
        
        for strategy in strategies:
            result = strategy(request, response, spider)
            if result:
                return result
        
        # If all strategies fail, return the original response
        spider.logger.error(f"All anti-blocking strategies failed for {request.url}")
        return response
    
    def _strategy_change_user_agent(self, request, response, spider):
        """Strategy: Change user agent and retry."""
        spider.logger.info("Anti-blocking: Changing user agent")
        request.headers['User-Agent'] = self._get_random_user_agent()
        return request
    
    def _strategy_switch_proxy(self, request, response, spider):
        """Strategy: Switch to a different proxy."""
        if self.proxy_list:
            spider.logger.info("Anti-blocking: Switching proxy")
            request.meta['proxy'] = self._get_next_proxy()
            return request
        return None
    
    def _strategy_add_delay(self, request, response, spider):
        """Strategy: Add significant delay before retry."""
        spider.logger.info("Anti-blocking: Adding extended delay")
        time.sleep(random.uniform(10, 30))  # 10-30 second delay
        return request
    
    def _strategy_rotate_ip(self, request, response, spider):
        """Strategy: Implement IP rotation (if available)."""
        # This would integrate with external IP rotation services
        spider.logger.info("Anti-blocking: Rotating IP address")
        # Implementation would depend on specific IP rotation service
        return None
    
    def _generate_browser_features(self) -> Dict[str, Any]:
        """Generate realistic browser feature headers."""
        return {
            'viewport': 'width=device-width, initial-scale=1.0',
            'sec_ch_ua': '"Chromium";v="91", " Not;A Brand";v="99"',
            'sec_ch_ua_mobile': '?0',
            'sec_ch_ua_platform': '"Windows"',
        }
    
    def validate_proxy(self, proxy: str) -> bool:
        """Validate if a proxy is working."""
        try:
            test_url = 'http://httpbin.org/ip'
            response = requests.get(
                test_url,
                proxies={'http': proxy, 'https': proxy},
                timeout=10
            )
            return response.status_code == 200
        except:
            return False
    
    def get_proxy_health(self) -> Dict[str, Any]:
        """Get health status of proxy list."""
        working_proxies = []
        failed_proxies = []
        
        for proxy in self.proxy_list[:5]:  # Test first 5 proxies
            if self.validate_proxy(proxy):
                working_proxies.append(proxy)
            else:
                failed_proxies.append(proxy)
        
        return {
            'total_proxies': len(self.proxy_list),
            'working_proxies': len(working_proxies),
            'failed_proxies': len(failed_proxies),
            'health_percentage': (len(working_proxies) / max(len(self.proxy_list), 1)) * 100
        }