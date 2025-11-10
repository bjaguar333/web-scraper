# -*- coding: utf-8 -*-
import logging
import time
import random
from typing import Dict, Any, Optional
from scrapy import signals
from scrapy.exceptions import IgnoreRequest
from twisted.internet.error import DNSLookupError, TimeoutError, TCPTimedOutError


class ErrorHandlerMiddleware:
    """
    Comprehensive error handling middleware for web scraping.
    Handles various types of errors and implements recovery strategies.
    """
    
    def __init__(self, crawler):
        self.crawler = crawler
        self.settings = crawler.settings
        self.logger = logging.getLogger('ErrorHandler')
        
        # Error tracking
        self.error_stats = {
            'dns_errors': 0,
            'timeout_errors': 0,
            'connection_errors': 0,
            'http_errors': 0,
            'parsing_errors': 0,
            'retry_successes': 0,
            'retry_failures': 0,
        }
        
        # Retry configuration
        self.max_retries = self.settings.getint('RETRY_TIMES', 3)
        self.retry_delays = self.settings.getlist('RETRY_DELAYS', [5, 10, 30])
        
    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls(crawler)
        crawler.signals.connect(middleware.spider_opened, signals.spider_opened)
        crawler.signals.connect(middleware.spider_closed, signals.spider_closed)
        return middleware
    
    def spider_opened(self, spider):
        spider.logger.info('ErrorHandlerMiddleware opened')
    
    def spider_closed(self, spider):
        spider.logger.info('ErrorHandlerMiddleware closed')
        spider.logger.info(f'Error statistics: {self.error_stats}')
    
    def process_exception(self, request, exception, spider):
        """
        Handle exceptions during request processing.
        """
        error_type = type(exception).__name__
        self.logger.warning(f"Exception processing {request.url}: {error_type} - {str(exception)}")
        
        # Update error statistics
        self._update_error_stats(exception)
        
        # Implement appropriate recovery strategy
        recovery_strategy = self._get_recovery_strategy(exception, request)
        
        if recovery_strategy:
            return recovery_strategy(request, exception, spider)
        
        # If no recovery strategy, let the exception propagate
        spider.logger.error(f"No recovery strategy for {error_type} on {request.url}")
        return None
    
    def process_response(self, request, response, spider):
        """
        Handle HTTP response errors.
        """
        if response.status >= 400:
            self.error_stats['http_errors'] += 1
            self.logger.warning(f"HTTP error {response.status} for {request.url}")
            
            recovery_strategy = self._get_http_recovery_strategy(response.status, request)
            if recovery_strategy:
                return recovery_strategy(request, response, spider)
        
        return response
    
    def _update_error_stats(self, exception):
        """Update error statistics based on exception type."""
        if isinstance(exception, DNSLookupError):
            self.error_stats['dns_errors'] += 1
        elif isinstance(exception, (TimeoutError, TCPTimedOutError)):
            self.error_stats['timeout_errors'] += 1
        elif 'Connection' in type(exception).__name__:
            self.error_stats['connection_errors'] += 1
    
    def _get_recovery_strategy(self, exception, request):
        """Get appropriate recovery strategy for the exception."""
        strategies = {
            DNSLookupError: self._handle_dns_error,
            TimeoutError: self._handle_timeout_error,
            TCPTimedOutError: self._handle_timeout_error,
        }
        
        # Add connection error strategies
        for error_type in ['ConnectionError', 'ConnectionRefusedError', 'ConnectError']:
            if error_type in type(exception).__name__:
                return self._handle_connection_error
        
        return strategies.get(type(exception))
    
    def _get_http_recovery_strategy(self, status_code, request):
        """Get recovery strategy for HTTP error codes."""
        strategies = {
            403: self._handle_forbidden_error,      # Forbidden
            404: self._handle_not_found_error,      # Not Found
            429: self._handle_rate_limit_error,     # Too Many Requests
            500: self._handle_server_error,         # Internal Server Error
            502: self._handle_bad_gateway_error,    # Bad Gateway
            503: self._handle_service_unavailable,  # Service Unavailable
            504: self._handle_gateway_timeout,      # Gateway Timeout
        }
        
        return strategies.get(status_code)
    
    def _handle_dns_error(self, request, exception, spider):
        """Handle DNS lookup errors."""
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            spider.logger.info(f"Retrying DNS error for {request.url} (attempt {retry_count + 1})")
            return self._retry_request(request, retry_count, 'dns_error')
        else:
            spider.logger.error(f"Max retries exceeded for DNS error on {request.url}")
            return self._finalize_failed_request(request, 'dns_error')
    
    def _handle_timeout_error(self, request, exception, spider):
        """Handle timeout errors."""
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            spider.logger.info(f"Retrying timeout error for {request.url} (attempt {retry_count + 1})")
            
            # Increase timeout for retry
            request.meta['download_timeout'] = request.meta.get('download_timeout', 180) * 1.5
            
            return self._retry_request(request, retry_count, 'timeout_error')
        else:
            spider.logger.error(f"Max retries exceeded for timeout error on {request.url}")
            return self._finalize_failed_request(request, 'timeout_error')
    
    def _handle_connection_error(self, request, exception, spider):
        """Handle connection errors."""
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            spider.logger.info(f"Retrying connection error for {request.url} (attempt {retry_count + 1})")
            
            # Implement progressive backoff
            delay = self.retry_delays[min(retry_count, len(self.retry_delays) - 1)]
            time.sleep(delay)
            
            return self._retry_request(request, retry_count, 'connection_error')
        else:
            spider.logger.error(f"Max retries exceeded for connection error on {request.url}")
            return self._finalize_failed_request(request, 'connection_error')
    
    def _handle_forbidden_error(self, request, response, spider):
        """Handle 403 Forbidden errors."""
        spider.logger.warning(f"Access forbidden for {request.url}")
        
        # Check if this is a blocking page
        if self._is_blocking_page(response):
            spider.logger.warning("403 response appears to be a blocking page")
            return self._handle_blocking(request, response, spider)
        
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            spider.logger.info(f"Retrying 403 error for {request.url}")
            
            # Try different anti-detection strategies
            modified_request = self._apply_anti_detection_strategies(request)
            return self._retry_request(modified_request, retry_count, 'forbidden_error')
        else:
            spider.logger.error(f"Max retries exceeded for 403 error on {request.url}")
            return self._finalize_failed_request(request, 'forbidden_error')
    
    def _handle_not_found_error(self, request, response, spider):
        """Handle 404 Not Found errors."""
        spider.logger.warning(f"Page not found: {request.url}")
        
        # Don't retry 404 errors - the page likely doesn't exist
        spider.logger.info(f"Skipping retry for 404 error on {request.url}")
        return self._finalize_failed_request(request, 'not_found_error')
    
    def _handle_rate_limit_error(self, request, response, spider):
        """Handle 429 Too Many Requests errors."""
        spider.logger.warning(f"Rate limited for {request.url}")
        
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            # Implement exponential backoff for rate limiting
            delay = min(300, 5 * (2 ** retry_count))  # Max 5 minutes
            spider.logger.info(f"Waiting {delay} seconds before retry for rate limit")
            time.sleep(delay)
            
            return self._retry_request(request, retry_count, 'rate_limit_error')
        else:
            spider.logger.error(f"Max retries exceeded for rate limit on {request.url}")
            return self._finalize_failed_request(request, 'rate_limit_error')
    
    def _handle_server_error(self, request, response, spider):
        """Handle 500 Internal Server Error."""
        spider.logger.warning(f"Server error for {request.url}")
        
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            spider.logger.info(f"Retrying server error for {request.url}")
            
            # Wait before retrying server errors
            time.sleep(self.retry_delays[min(retry_count, len(self.retry_delays) - 1)])
            
            return self._retry_request(request, retry_count, 'server_error')
        else:
            spider.logger.error(f"Max retries exceeded for server error on {request.url}")
            return self._finalize_failed_request(request, 'server_error')
    
    def _handle_bad_gateway_error(self, request, response, spider):
        """Handle 502 Bad Gateway errors."""
        return self._handle_server_error(request, response, spider)
    
    def _handle_service_unavailable(self, request, response, spider):
        """Handle 503 Service Unavailable errors."""
        spider.logger.warning(f"Service unavailable for {request.url}")
        
        retry_count = request.meta.get('retry_count', 0)
        
        if retry_count < self.max_retries:
            # Longer wait for service unavailable
            delay = min(600, 30 * (retry_count + 1))  # Max 10 minutes
            spider.logger.info(f"Waiting {delay} seconds for service to become available")
            time.sleep(delay)
            
            return self._retry_request(request, retry_count, 'service_unavailable')
        else:
            spider.logger.error(f"Max retries exceeded for service unavailable on {request.url}")
            return self._finalize_failed_request(request, 'service_unavailable')
    
    def _handle_gateway_timeout(self, request, response, spider):
        """Handle 504 Gateway Timeout errors."""
        return self._handle_timeout_error(request, None, spider)
    
    def _handle_blocking(self, request, response, spider):
        """Handle cases where the request is being blocked."""
        spider.logger.warning(f"Request blocked for {request.url}")
        
        blocking_strategies = [
            self._strategy_rotate_user_agent,
            self._strategy_use_proxy,
            self._strategy_change_headers,
            self._strategy_wait_extended,
        ]
        
        for strategy in blocking_strategies:
            modified_request = strategy(request, spider)
            if modified_request:
                retry_count = request.meta.get('retry_count', 0)
                return self._retry_request(modified_request, retry_count, 'blocking')
        
        spider.logger.error(f"All blocking strategies failed for {request.url}")
        return self._finalize_failed_request(request, 'blocking')
    
    def _strategy_rotate_user_agent(self, request, spider):
        """Strategy: Rotate user agent."""
        spider.logger.info("Blocking recovery: Rotating user agent")
        from fake_useragent import UserAgent
        ua = UserAgent()
        request.headers['User-Agent'] = ua.random
        return request
    
    def _strategy_use_proxy(self, request, spider):
        """Strategy: Use a proxy server."""
        # This would integrate with your proxy rotation system
        spider.logger.info("Blocking recovery: Using proxy")
        # Implementation depends on your proxy setup
        return request
    
    def _strategy_change_headers(self, request, spider):
        """Strategy: Change request headers."""
        spider.logger.info("Blocking recovery: Changing headers")
        
        # Remove potentially suspicious headers
        headers_to_remove = ['X-Requested-With', 'X-Forwarded-For']
        for header in headers_to_remove:
            if header in request.headers:
                del request.headers[header]
        
        # Add more realistic headers
        request.headers['Accept-Language'] = 'en-US,en;q=0.9'
        request.headers['Accept-Encoding'] = 'gzip, deflate, br'
        
        return request
    
    def _strategy_wait_extended(self, request, spider):
        """Strategy: Wait for an extended period."""
        spider.logger.info("Blocking recovery: Waiting 5 minutes")
        time.sleep(300)  # Wait 5 minutes
        return request
    
    def _is_blocking_page(self, response) -> bool:
        """Check if the response is a blocking page."""
        blocking_indicators = [
            'access denied' in response.text.lower(),
            'blocked' in response.text.lower(),
            'captcha' in response.text.lower(),
            'cloudflare' in response.text.lower(),
            'distil' in response.text.lower(),  # Distil Networks
            'incapsula' in response.text.lower(),  # Imperva Incapsula
        ]
        
        return any(blocking_indicators)
    
    def _retry_request(self, request, retry_count, error_type):
        """Prepare a request for retry."""
        request.meta['retry_count'] = retry_count + 1
        request.meta['error_type'] = error_type
        request.meta['dont_filter'] = True  # Allow retrying the same URL
        
        self.logger.info(f"Scheduling retry for {request.url} (attempt {retry_count + 1})")
        return request
    
    def _finalize_failed_request(self, request, error_type):
        """Finalize a request that has failed after all retries."""
        self.error_stats['retry_failures'] += 1
        
        self.logger.error(f"Request failed permanently: {request.url} - {error_type}")
        
        # You could log this to a separate file or database
        failed_request_info = {
            'url': request.url,
            'error_type': error_type,
            'timestamp': time.time(),
            'retry_count': request.meta.get('retry_count', 0)
        }
        
        # Here you could save failed_request_info to a database or file
        self._log_failed_request(failed_request_info)
        
        raise IgnoreRequest(f"Permanently failed after retries: {error_type}")
    
    def _log_failed_request(self, failed_request_info):
        """Log information about failed requests."""
        # This could be extended to save to a database or file
        self.logger.error(f"Failed request details: {failed_request_info}")
    
    def _apply_anti_detection_strategies(self, request):
        """Apply various anti-detection strategies to a request."""
        # Rotate user agent
        from fake_useragent import UserAgent
        ua = UserAgent()
        request.headers['User-Agent'] = ua.random
        
        # Add random delay
        time.sleep(random.uniform(2, 10))
        
        # Modify headers
        if 'Referer' in request.headers:
            del request.headers['Referer']
        
        return request
    
    def get_error_summary(self) -> Dict[str, Any]:
        """Get a summary of error statistics."""
        total_errors = sum(self.error_stats.values())
        
        return {
            'total_errors': total_errors,
            'error_breakdown': self.error_stats,
            'success_rate': (1 - (self.error_stats['retry_failures'] / max(total_errors, 1))) * 100
        }