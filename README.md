# WEB SCRAPER - AI-Powered Web Scraping Framework

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-blue" alt="Python Version">
  <img src="https://img.shields.io/badge/Scrapy-2.8%2B-green" alt="Scrapy Version">
  <img src="https://img.shields.io/badge/AI--Powered-Selector_Detection-orange" alt="AI-Powered">
  <img src="https://img.shields.io/badge/Anti--Detection-Bypass-red" alt="Anti-Detection">
</p>

A modern, AI-powered web scraping framework built on Scrapy with enterprise-grade features including anti-detection bypass, automatic selector detection, multi-format storage, and cloud deployment capabilities.

## 🚀 Features

- **🧠 AI-Powered Scraping**: Automatic CSS selector detection using machine learning
- **🛡️ Anti-Detection System**: Rotating user agents, proxies, browser fingerprinting
- **📊 Data Quality Pipeline**: Validation, cleaning, and normalization
- **☁️ Multi-Platform Deployment**: Docker, Kubernetes, AWS, GCP, Azure
- **🔧 Configuration-Driven**: JSON/YAML configurations for easy setup
- **🔄 Built-in Retry Logic**: Intelligent error handling and recovery
- **💾 Multiple Storage Backends**: JSON, CSV, SQLite, Parquet, cloud storage
- **📈 Monitoring Ready**: Built-in metrics and monitoring support

## Quick Start

### Installation

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/WEB_SCRAPER.git
cd WEB_SCRAPER
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Set up environment variables** (optional):
```bash
cp .env.example .env
# Edit .env with your API keys and settings
```

### Basic Usage

Run a spider with a configuration file:

```bash
python main.py run --config configs/ecommerce_spider.json
```

### Example Configuration

Create a configuration file `configs/my_spider.json`:

```json
{
  "name": "my_ecommerce_spider",
  "type": "ecommerce",
  "description": "Spider for product data extraction",
  "scraping_rules": {
    "allowed_domains": ["example-store.com"],
    "start_urls": [
      "https://example-store.com/products",
      "https://example-store.com/categories"
    ],
    "js_render": false,
    "max_depth": 2,
    "request_delay": 2.5,
    "timeout": 30
  },
  "extraction_rules": {
    "auto_detect": true,
    "fields": {
      "title": {
        "selector": "h1.product-title",
        "required": true
      },
      "price": {
        "selector": ".price",
        "processor": "number"
      },
      "description": {
        "selector": ".product-description"
      }
    }
  },
  "anti_detection": {
    "user_agent_rotation": true,
    "proxy_rotation": false
  }
}
```

## 📖 Documentation

### Creating a New Spider

Generate a new spider template:

```bash
python main.py create --name my_website --type ecommerce
```

This creates:
- `spiders/my_website.py` - Spider code template
- `configs/my_website_config.json` - Configuration template

### Deployment

Generate deployment files for your preferred platform:

```bash
# Docker deployment
python main.py deploy --config configs/my_spider.json --platform docker

# Kubernetes deployment
python main.py deploy --config configs/my_spider.json --platform kubernetes

# AWS deployment
python main.py deploy --config configs/my_spider.json --platform aws
```

### Available Commands

| Command | Description |
|---------|-------------|
| `run --config <file>` | Run a spider with configuration |
| `deploy --config <file> --platform <platform>` | Generate deployment files |
| `create --name <name> --type <type>` | Create a new spider template |
| `validate --config <file>` | Validate configuration file |

## 🏗️ Architecture

### Core Components

1. **Base Spider** (`spiders/base_spider.py`)
   - AI-powered selector detection
   - Configuration-driven scraping
   - Built-in error handling

2. **Middleware Layer**
   - Anti-detection measures
   - Request throttling
   - Error recovery

3. **Pipeline System**
   - Data validation with JSON schemas
   - Advanced cleaning and normalization
   - Multi-format storage

4. **Utility Modules**
   - Configuration management
   - Deployment automation
   - Monitoring integration

### Data Flow

```
Configuration → Spider → Middleware → Extraction → Pipelines → Storage
     ↓              ↓          ↓           ↓          ↓         ↓
   JSON        AI-Powered  Anti-Detection  Fields  Validation  JSON/CSV
   Files       Selection     Measures     Extraction Cleaning  SQLite/Cloud
```

## 🛡️ Anti-Detection Features

The framework includes multiple anti-detection measures:

- **User Agent Rotation**: Automatic cycling of realistic user agents
- **Request Throttling**: Intelligent delay between requests
- **Browser Fingerprinting**: Simulates real browser behavior
- **Proxy Support**: Rotating proxy integration
- **JavaScript Rendering**: Optional headless browser support
- **Request Randomization**: Varies request patterns and timing

### Enabling Anti-Detection

```json
{
  "anti_detection": {
    "user_agent_rotation": true,
    "proxy_rotation": true,
    "proxy_list": [
      "http://proxy1:port",
      "http://proxy2:port"
    ],
    "browser_fingerprinting": true,
    "request_throttling": true,
    "random_delay": true
  }
}
```

## 💾 Storage Options

The framework supports multiple storage backends:

### Local Storage
- **JSON**: Human-readable, easy to process
- **CSV**: Excel-friendly, good for analysis
- **SQLite**: Lightweight database with querying
- **Parquet**: Efficient for large datasets

### Cloud Storage
- **AWS S3**: Scalable object storage
- **Google Cloud Storage**: GCP integration
- **Azure Blob Storage**: Microsoft Azure support

### Database Integration
- **PostgreSQL**: Advanced querying capabilities
- **MongoDB**: Flexible document storage
- **MySQL**: Traditional relational database

Configure storage in your spider configuration:

```json
{
  "output_settings": {
    "format": "json",
    "batch_size": 1000,
    "database": {
      "type": "postgresql",
      "host": "localhost",
      "database": "scraped_data"
    }
  }
}
```

## 🚀 Deployment

### Docker Deployment

1. Generate Docker files:
```bash
python main.py deploy --config configs/my_spider.json --platform docker
```

2. Build and run:
```bash
cd deploy/docker
docker build -t my-spider .
docker run -v $(pwd)/output:/app/output my-spider
```

### Kubernetes Deployment

1. Generate Kubernetes manifests:
```bash
python main.py deploy --config configs/my_spider.json --platform kubernetes
```

2. Deploy to cluster:
```bash
kubectl apply -f deploy/kubernetes/
```

### Cloud Deployment

Supported platforms:
- **AWS**: Lambda, ECS, EKS
- **Google Cloud**: Cloud Functions, Cloud Run
- **Azure**: Functions, Container Instances

## 📊 Monitoring and Metrics

Built-in monitoring capabilities:

- **Request Metrics**: Success/failure rates, response times
- **Data Quality**: Validation success rates, completeness scores
- **Performance**: Items per minute, memory usage
- **Error Tracking**: Detailed error logging and alerting

### Integration with Monitoring Tools

- **Prometheus**: Pull-based metrics collection
- **Grafana**: Visualization dashboards
- **Sentry**: Error tracking and alerting
- **ELK Stack**: Log aggregation and analysis

## 🧪 Testing

Run the test suite:

```bash
python -m pytest tests/ -v
```

Test specific components:
```bash
# Test spiders
python -m pytest tests/test_spiders.py

# Test pipelines
python -m pytest tests/test_pipelines.py

# Test utilities
python -m pytest tests/test_utils.py
```

## 🔧 Configuration Reference

### Spider Configuration Structure

```json
{
  "name": "spider_name",
  "type": "ecommerce|news|base",
  "scraping_rules": {
    "allowed_domains": [],
    "start_urls": [],
    "js_render": false,
    "max_depth": 3,
    "request_delay": 2.0,
    "timeout": 30,
    "max_pages": 1000
  },
  "extraction_rules": {
    "auto_detect": true,
    "fields": {
      "field_name": {
        "selector": "css.selector",
        "required": false,
        "processor": "strip|number|url_join"
      }
    }
  },
  "navigation_rules": {
    "pagination": {
      "next_page_selector": ".next-page"
    }
  },
  "output_settings": {
    "format": "json|csv|sqlite|parquet",
    "batch_size": 1000
  },
  "anti_detection": {
    "user_agent_rotation": true,
    "proxy_rotation": false
  },
  "deployment": {
    "platform": "docker|kubernetes|aws",
    "resources": {
      "memory_limit": "512M",
      "cpu_limit": 1.0
    }
  }
}
```

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Development Setup

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

### Code Style

We use:
- **Black** for code formatting
- **Flake8** for linting
- **Mypy** for type checking
- **Pre-commit** hooks for quality assurance

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built on the amazing [Scrapy](https://scrapy.org/) framework
- Inspired by modern web scraping best practices
- Thanks to all contributors and the open-source community

## 🆘 Support

- **Documentation**: Check this README and code comments
- **Issues**: [GitHub Issues](https://github.com/yourusername/WEB_SCRAPER/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/WEB_SCRAPER/discussions)
- **Email**: support@yourdomain.com

---

<p align="center">
  Made with ❤️ for the web scraping community
</p>

**Note**: Always respect robots.txt, terms of service, and legal requirements when scraping websites.
