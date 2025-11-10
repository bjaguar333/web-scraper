# -*- coding: utf-8 -*-

# Scrapy settings for web_scraper project
import os
from dotenv import load_dotenv

load_dotenv()

BOT_NAME = 'web_scraper'

SPIDER_MODULES = ['web_scraper.spiders']
NEWSPIDER_MODULE = 'web_scRAper.spiders'

# 🔧 Core Scrapy Settings
ROBOTSTXT_OBEY = False
CONCURRENT_REQUESTS = 16
CONCURRENT_REQUESTS_PER_DOMAIN = 8
DOWNLOAD_DELAY = 1.0
RANDOMIZE_DOWNLOAD_DELAY = True

# 🌐 Playwright Integration
DOWNLOAD_HANDLERS = {
    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",
}

TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
PLAYWRIGHT_BROWSER_TYPE = "chromium"
PLAYWRIGHT_LAUNCH_OPTIONS = {
    "headless": True,
    "timeout": 30000,
}

# 🔒 Anti-Detection Settings
# User Agent Rotation
USER_AGENT = 'web_scraper (+https://github.com/your-org/web-scraper)'
FAKEUSERAGENT_PROVIDERS = [
    'scrapy_fake_useragents.providers.FakeUserAgentProvider',
    'scrapy_fake_useragents.providers.FakerProvider',
    'scrapy_fake_useragents.providers.FixedUserAgentProvider',
]

# Proxy Settings
ROTATING_PROXY_LIST = [
    # Add your proxy list here or load from environment
]

# Middleware Configuration
DOWNLOADER_MIDDLEWARES = {
    # Playwright middleware
    'scrapy_playwright.middleware.PlaywrightMiddleware': 800,
    
    # Proxy rotation
    'rotating_proxies.middleware.RotatingProxyMiddleware': 610,
    'rotating_proxies.middleware.BanDetectionMiddleware': 620,
    
    # User agent rotation
    'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
    'scrapy_fake_useragents.middleware.RandomUserAgentMiddleware': 400,
    
    # Custom middleware
    'web_scraper.middleware.anti_detection.AntiDetectionMiddleware': 543,
    'web_scraper.middleware.error_handler.ErrorHandlerMiddleware': 544,
}

# Pipeline Configuration
ITEM_PIPELINES = {
    'web_scraper.pipelines.validation.DataValidationPipeline': 100,
    'web_scraper.pipelines.cleaning.DataCleaningPipeline': 200,
    'web_scraper.pipelines.export.MultiFormatExportPipeline': 300,
    'web_scraper.pipelines.database.DatabasePipeline': 400,
}

# ⚙️ Advanced Settings
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 5
AUTOTHROTTLE_MAX_DELAY = 60
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0

# Retry settings
RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 522, 524, 408, 429]

# Cache settings
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 3600
HTTPCACHE_DIR = 'httpcache'
HTTPCACHE_IGNORE_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# 🔍 Debugging & Logging
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s [%(name)s] %(levelname)s: %(message)s'
LOG_DATEFORMAT = '%Y-%m-%d %H:%M:%S'

# Custom settings for monitoring
STATS_CLASS = 'web_scraper.monitoring.stats.CustomStatsCollector'

# 🗄️ Database Settings
DATABASE_CONFIG = {
    'postgresql': {
        'drivername': 'postgresql',
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432'),
        'username': os.getenv('DB_USER', 'scraper'),
        'password': os.getenv('DB_PASSWORD', ''),
        'database': os.getenv('DB_NAME', 'scraped_data'),
    },
    'mongodb': {
        'host': os.getenv('MONGO_HOST', 'localhost'),
        'port': int(os.getenv('MONGO_PORT', '27017')),
        'database': os.getenv('MONGO_DB', 'scraped_data'),
    }
}

# 📊 Export Settings
EXPORT_FORMATS = ['json', 'csv', 'parquet', 'xlsx']
EXPORT_DIR = 'exports'
EXPORT_BATCH_SIZE = 1000

# 🛡️ Security & Compliance
COOKIES_ENABLED = True
COOKIES_DEBUG = False

# Domain-specific settings
CUSTOM_SETTINGS = {
    'rate_limits': {
        'default': {'delay': 2.0, 'concurrent': 4},
        'ecommerce': {'delay': 3.0, 'concurrent': 2},
        'news': {'delay': 1.0, 'concurrent': 8},
    }
}

# Environment-specific settings
if os.getenv('ENVIRONMENT') == 'production':
    LOG_LEVEL = 'WARNING'
    CONCURRENT_REQUESTS = 32
    DOWNLOAD_DELAY = 2.0