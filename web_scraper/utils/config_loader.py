# -*- coding: utf-8 -*-
import json
import yaml
import os
from typing import Dict, Any, List, Union
from pathlib import Path
import jsonschema
from jsonschema import validate


class ConfigLoader:
    """
    Configuration loader for web scraping projects.
    Supports JSON, YAML, and environment-based configurations.
    """
    
    # JSON schema for configuration validation
    CONFIG_SCHEMA = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "description": {"type": "string"},
            "scraping_rules": {
                "type": "object",
                "properties": {
                    "allowed_domains": {"type": "array", "items": {"type": "string"}},
                    "start_urls": {"type": "array", "items": {"type": "string"}},
                    "js_render": {"type": "boolean"},
                    "max_depth": {"type": "integer", "minimum": 0},
                    "request_delay": {"type": "number", "minimum": 0},
                    "timeout": {"type": "number", "minimum": 0},
                    "max_pages": {"type": "integer", "minimum": 1},
                },
                "required": ["allowed_domains", "start_urls"]
            },
            "extraction_rules": {
                "type": "object",
                "patternProperties": {
                    "^.*$": {
                        "type": "object",
                        "properties": {
                            "selector": {"type": "string"},
                            "auto_detect": {"type": "boolean"},
                            "fields": {
                                "type": "object",
                                "patternProperties": {
                                    "^.*$": {
                                        "type": "object",
                                        "properties": {
                                            "selector": {"type": "string"},
                                            "attr": {"type": "string"},
                                            "processor": {"type": "string"},
                                            "required": {"type": "boolean"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "navigation_rules": {
                "type": "object",
                "properties": {
                    "pagination": {
                        "type": "object",
                        "properties": {
                            "next_page_selector": {"type": "string"},
                            "max_pages": {"type": "integer"}
                        }
                    },
                    "follow_links": {
                        "type": "object",
                        "properties": {
                            "selectors": {"type": "array", "items": {"type": "string"}},
                            "allowed_patterns": {"type": "array", "items": {"type": "string"}},
                            "forbidden_patterns": {"type": "array", "items": {"type": "string"}}
                        }
                    }
                }
            },
            "output_settings": {
                "type": "object",
                "properties": {
                    "format": {"type": "string", "enum": ["json", "csv", "parquet", "xlsx"]},
                    "batch_size": {"type": "integer", "minimum": 1},
                    "database": {"type": "string"},
                    "file_prefix": {"type": "string"}
                }
            },
            "anti_detection": {
                "type": "object",
                "properties": {
                    "user_agent_rotation": {"type": "boolean"},
                    "proxy_rotation": {"type": "boolean"},
                    "browser_fingerprinting": {"type": "boolean"},
                    "request_throttling": {"type": "boolean"}
                }
            }
        },
        "required": ["name", "scraping_rules"]
    }
    
    @classmethod
    def load_config(cls, config_path: str = None, config_data: Dict = None) -> Dict[str, Any]:
        """
        Load configuration from file or direct data.
        
        Args:
            config_path: Path to configuration file (JSON or YAML)
            config_data: Direct configuration dictionary
            
        Returns:
            Validated configuration dictionary
        """
        if config_data:
            config = config_data
        elif config_path:
            config = cls._load_from_file(config_path)
        else:
            raise ValueError("Either config_path or config_data must be provided")
        
        # Validate configuration
        cls.validate_config(config)
        
        # Apply environment variables
        config = cls._apply_environment_overrides(config)
        
        # Set defaults
        config = cls._set_defaults(config)
        
        return config
    
    @classmethod
    def _load_from_file(cls, config_path: str) -> Dict[str, Any]:
        """Load configuration from file."""
        path = Path(config_path)
        
        if not path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(path, 'r', encoding='utf-8') as file:
            if path.suffix.lower() == '.json':
                return json.load(file)
            elif path.suffix.lower() in ['.yaml', '.yml']:
                return yaml.safe_load(file)
            else:
                raise ValueError(f"Unsupported config format: {path.suffix}")
    
    @classmethod
    def validate_config(cls, config: Dict[str, Any]):
        """Validate configuration against schema."""
        try:
            validate(instance=config, schema=cls.CONFIG_SCHEMA)
        except jsonschema.ValidationError as e:
            raise ValueError(f"Configuration validation failed: {e.message}")
    
    @classmethod
    def _apply_environment_overrides(cls, config: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment variable overrides to configuration."""
        # Override database settings
        if 'output_settings' in config and 'database' in config['output_settings']:
            db_config = config['output_settings']['database']
            
            # PostgreSQL overrides
            if db_config.get('type') == 'postgresql':
                db_config['host'] = os.getenv('DB_HOST', db_config.get('host', 'localhost'))
                db_config['port'] = os.getenv('DB_PORT', db_config.get('port', '5432'))
                db_config['username'] = os.getenv('DB_USER', db_config.get('username'))
                db_config['password'] = os.getenv('DB_PASSWORD', db_config.get('password'))
        
        # Override proxy settings
        if 'anti_detection' in config and config['anti_detection'].get('proxy_rotation'):
            proxy_list = os.getenv('PROXY_LIST')
            if proxy_list:
                config['anti_detection']['proxy_list'] = proxy_list.split(',')
        
        return config
    
    @classmethod
    def _set_defaults(cls, config: Dict[str, Any]) -> Dict[str, Any]:
        """Set default values for missing configuration options."""
        # Scraping rules defaults
        scraping_rules = config.setdefault('scraping_rules', {})
        scraping_rules.setdefault('js_render', False)
        scraping_rules.setdefault('max_depth', 3)
        scraping_rules.setdefault('request_delay', 2.0)
        scraping_rules.setdefault('timeout', 30)
        scraping_rules.setdefault('max_pages', 1000)
        
        # Anti-detection defaults
        anti_detection = config.setdefault('anti_detection', {})
        anti_detection.setdefault('user_agent_rotation', True)
        anti_detection.setdefault('proxy_rotation', False)
        anti_detection.setdefault('browser_fingerprinting', True)
        anti_detection.setdefault('request_throttling', True)
        
        # Output settings defaults
        output_settings = config.setdefault('output_settings', {})
        output_settings.setdefault('format', 'json')
        output_settings.setdefault('batch_size', 1000)
        output_settings.setdefault('file_prefix', 'scraped_data')
        
        return config
    
    @classmethod
    def create_template_config(cls, config_type: str = "generic") -> Dict[str, Any]:
        """
        Create a template configuration for different website types.
        
        Args:
            config_type: Type of website ('generic', 'ecommerce', 'news', 'social')
            
        Returns:
            Template configuration dictionary
        """
        templates = {
            "generic": {
                "name": "generic_website",
                "description": "Generic website scraping configuration",
                "scraping_rules": {
                    "allowed_domains": ["example.com"],
                    "start_urls": ["https://example.com"],
                    "js_render": False,
                    "max_depth": 2,
                    "request_delay": 2.0
                },
                "extraction_rules": {
                    "articles": {
                        "selector": "article, .post, .content",
                        "auto_detect": True,
                        "fields": {
                            "title": {"selector": "h1, h2, .title", "required": True},
                            "content": {"selector": ".content, .post-content", "required": True},
                            "date": {"selector": ".date, time", "attr": "datetime"},
                            "author": {"selector": ".author, .byline"}
                        }
                    }
                }
            },
            "ecommerce": {
                "name": "ecommerce_site",
                "description": "E-commerce product scraping configuration",
                "scraping_rules": {
                    "allowed_domains": ["shop.example.com"],
                    "start_urls": ["https://shop.example.com/products"],
                    "js_render": True,
                    "max_depth": 3,
                    "request_delay": 3.0
                },
                "extraction_rules": {
                    "products": {
                        "selector": ".product, .item, [data-product]",
                        "fields": {
                            "title": {"selector": ".product-title, .name", "required": True},
                            "price": {"selector": ".price, .current-price", "required": True},
                            "original_price": {"selector": ".original-price, .was-price"},
                            "image": {"selector": "img", "attr": "src"},
                            "url": {"selector": "a", "attr": "href", "processor": "url_join"}
                        }
                    }
                },
                "navigation_rules": {
                    "pagination": {
                        "next_page_selector": ".next, .pagination-next"
                    },
                    "follow_links": {
                        "selectors": [".product-link", "a[href*='/product/']"],
                        "allowed_patterns": ["/product/", "/item/"]
                    }
                }
            },
            "news": {
                "name": "news_site",
                "description": "News article scraping configuration",
                "scraping_rules": {
                    "allowed_domains": ["news.example.com"],
                    "start_urls": ["https://news.example.com/latest"],
                    "js_render": False,
                    "max_depth": 2,
                    "request_delay": 1.0
                },
                "extraction_rules": {
                    "articles": {
                        "selector": "article, .news-item, .story",
                        "fields": {
                            "headline": {"selector": "h1, h2, .headline", "required": True},
                            "summary": {"selector": ".summary, .excerpt"},
                            "content": {"selector": ".article-content, .story-body", "required": True},
                            "publish_date": {"selector": ".publish-date, time", "attr": "datetime"},
                            "author": {"selector": ".author, .byline"},
                            "category": {"selector": ".category, .section"}
                        }
                    }
                }
            }
        }
        
        return templates.get(config_type, templates["generic"])
    
    @classmethod
    def save_config(cls, config: Dict[str, Any], file_path: str, format: str = "json"):
        """
        Save configuration to file.
        
        Args:
            config: Configuration dictionary
            file_path: Path where to save the file
            format: Output format ('json' or 'yaml')
        """
        path = Path(file_path)
        
        with open(path, 'w', encoding='utf-8') as file:
            if format.lower() == 'json':
                json.dump(config, file, indent=2, ensure_ascii=False)
            elif format.lower() in ['yaml', 'yml']:
                yaml.dump(config, file, default_flow_style=False, allow_unicode=True)
            else:
                raise ValueError(f"Unsupported format: {format}")
    
    @classmethod
    def merge_configs(cls, base_config: Dict[str, Any], override_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge two configurations, with override_config taking precedence.
        
        Args:
            base_config: Base configuration
            override_config: Configuration with overrides
            
        Returns:
            Merged configuration
        """
        def deep_merge(base, override):
            result = base.copy()
            
            for key, value in override.items():
                if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                    result[key] = deep_merge(result[key], value)
                else:
                    result[key] = value
            
            return result
        
        return deep_merge(base_config, override_config)