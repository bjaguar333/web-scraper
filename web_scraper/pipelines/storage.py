# -*- coding: utf-8 -*-
import json
import csv
import os
import sqlite3
from typing import Dict, Any, List, Optional
from datetime import datetime
from pathlib import Path
import pandas as pd
from scrapy import signals

class DataStoragePipeline:
    """
    Flexible data storage pipeline for scraped items.
    Supports multiple storage backends: JSON, CSV, SQLite, Parquet, and more.
    """
    
    def __init__(self):
        self.storage_stats = {
            'items_stored': 0,
            'batches_processed': 0,
            'storage_errors': 0,
            'last_storage_time': None
        }
        
        self.batch_buffer = []
        self.batch_size = 1000
        self.storage_backends = []
        
    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        pipeline.settings = crawler.settings
        crawler.signals.connect(pipeline.spider_opened, signals.spider_opened)
        crawler.signals.connect(pipeline.spider_closed, signals.spider_closed)
        return pipeline
    
    def spider_opened(self, spider):
        spider.logger.info('DataStoragePipeline opened')
        
        # Configure storage based on settings
        self._configure_storage(spider)
        
        # Create output directory if it doesn't exist
        output_dir = self.settings.get('OUTPUT_DIR', 'output')
        Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    def spider_closed(self, spider):
        # Process any remaining items in the buffer
        if self.batch_buffer:
            self._store_batch(spider)
        
        spider.logger.info('DataStoragePipeline closed')
        spider.logger.info(f'Storage statistics: {self.storage_stats}')
        
        # Close all storage connections
        self._close_storage_backends()
    
    def process_item(self, item, spider):
        """Process item and add to storage buffer."""
        self.batch_buffer.append(dict(item))
        
        # Check if batch size is reached
        if len(self.batch_buffer) >= self.batch_size:
            self._store_batch(spider)
        
        return item
    
    def _configure_storage(self, spider):
        """Configure storage backends based on settings."""
        storage_config = self.settings.getdict('STORAGE_CONFIG', {})
        
        # Default to JSON if no configuration provided
        if not storage_config:
            storage_config = {
                'json': {'enabled': True},
                'csv': {'enabled': True}
            }
        
        # Initialize configured backends
        backends = {
            'json': JSONStorageBackend,
            'csv': CSVStorageBackend,
            'sqlite': SQLiteStorageBackend,
            'parquet': ParquetStorageBackend,
        }
        
        for backend_name, config in storage_config.items():
            if config.get('enabled', False) and backend_name in backends:
                backend_class = backends[backend_name]
                backend = backend_class(config, self.settings, spider)
                self.storage_backends.append(backend)
                spider.logger.info(f"Initialized {backend_name} storage backend")
    
    def _store_batch(self, spider):
        """Store a batch of items using all configured backends."""
        if not self.batch_buffer:
            return
        
        batch_data = self.batch_buffer.copy()
        self.batch_buffer.clear()
        
        successful_stores = 0
        for backend in self.storage_backends:
            try:
                backend.store_batch(batch_data, spider)
                successful_stores += 1
            except Exception as e:
                spider.logger.error(f"Storage error in {backend.__class__.__name__}: {e}")
                self.storage_stats['storage_errors'] += 1
        
        if successful_stores > 0:
            self.storage_stats['items_stored'] += len(batch_data)
            self.storage_stats['batches_processed'] += 1
            self.storage_stats['last_storage_time'] = datetime.now().isoformat()
        
        spider.logger.info(f"Stored batch of {len(batch_data)} items")
    
    def _close_storage_backends(self):
        """Close all storage backend connections."""
        for backend in self.storage_backends:
            try:
                backend.close()
            except Exception as e:
                self.logger.error(f"Error closing storage backend: {e}")


class StorageBackend:
    """Base class for storage backends."""
    
    def __init__(self, config, settings, spider):
        self.config = config
        self.settings = settings
        self.spider = spider
        self.output_dir = settings.get('OUTPUT_DIR', 'output')
        
    def store_batch(self, batch_data, spider):
        raise NotImplementedError
    
    def close(self):
        pass


class JSONStorageBackend(StorageBackend):
    """JSON file storage backend."""
    
    def __init__(self, config, settings, spider):
        super().__init__(config, settings, spider)
        self.filename = config.get('filename', f'{spider.name}_data.json')
        self.file_path = Path(self.output_dir) / self.filename
        self.write_mode = config.get('write_mode', 'append')  # append or overwrite
        
        # Initialize file if in overwrite mode
        if self.write_mode == 'overwrite' and not self.file_path.exists():
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump([], f, indent=2, ensure_ascii=False)
    
    def store_batch(self, batch_data, spider):
        if self.write_mode == 'append':
            self._append_to_file(batch_data)
        else:
            self._overwrite_file(batch_data)
    
    def _append_to_file(self, batch_data):
        """Append batch data to existing JSON file."""
        if self.file_path.exists():
            with open(self.file_path, 'r', encoding='utf-8') as f:
                existing_data = json.load(f)
        else:
            existing_data = []
        
        existing_data.extend(batch_data)
        
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(existing_data, f, indent=2, ensure_ascii=False)
    
    def _overwrite_file(self, batch_data):
        """Overwrite JSON file with new batch data."""
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(batch_data, f, indent=2, ensure_ascii=False)


class CSVStorageBackend(StorageBackend):
    """CSV file storage backend."""
    
    def __init__(self, config, settings, spider):
        super().__init__(config, settings, spider)
        self.filename = config.get('filename', f'{spider.name}_data.csv')
        self.file_path = Path(self.output_dir) / self.filename
        self.write_mode = config.get('write_mode', 'append')
        
        # Track field names to ensure consistent CSV structure
        self.fieldnames = set()
    
    def store_batch(self, batch_data, spider):
        if not batch_data:
            return
        
        # Update field names from current batch
        for item in batch_data:
            self.fieldnames.update(item.keys())
        
        file_exists = self.file_path.exists()
        
        with open(self.file_path, 'a' if self.write_mode == 'append' and file_exists else 'w', 
                 encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(self.fieldnames))
            
            if not file_exists or self.write_mode == 'overwrite':
                writer.writeheader()
            
            for item in batch_data:
                # Ensure all items have all fieldnames
                row = {field: item.get(field, '') for field in self.fieldnames}
                writer.writerow(row)


class SQLiteStorageBackend(StorageBackend):
    """SQLite database storage backend."""
    
    def __init__(self, config, settings, spider):
        super().__init__(config, settings, spider)
        self.db_name = config.get('database', f'{spider.name}.db')
        self.db_path = Path(self.output_dir) / self.db_name
        self.table_name = config.get('table_name', 'scraped_data')
        
        self.connection = sqlite3.connect(self.db_path)
        self._create_table()
    
    def _create_table(self):
        """Create table if it doesn't exist."""
        # This is a simplified implementation - could be enhanced with schema detection
        create_table_sql = f"""
        CREATE TABLE IF NOT EXISTS {self.table_name} (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data JSON,
            scraped_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            spider_name TEXT
        )
        """
        
        cursor = self.connection.cursor()
        cursor.execute(create_table_sql)
        self.connection.commit()
    
    def store_batch(self, batch_data, spider):
        cursor = self.connection.cursor()
        
        insert_sql = f"""
        INSERT INTO {self.table_name} (data, spider_name)
        VALUES (?, ?)
        """
        
        for item in batch_data:
            cursor.execute(insert_sql, (json.dumps(item), spider.name))
        
        self.connection.commit()
    
    def close(self):
        if self.connection:
            self.connection.close()


class ParquetStorageBackend(StorageBackend):
    """Parquet file storage backend for efficient data storage."""
    
    def __init__(self, config, settings, spider):
        super().__init__(config, settings, spider)
        self.filename = config.get('filename', f'{spider.name}_data.parquet')
        self.file_path = Path(self.output_dir) / self.filename
        
    def store_batch(self, batch_data, spider):
        if not batch_data:
            return
        
        # Convert to DataFrame
        df = pd.DataFrame(batch_data)
        
        # Add metadata columns
        df['_scraped_timestamp'] = datetime.now()
        df['_spider_name'] = spider.name
        
        # Write to Parquet
        if self.file_path.exists():
            # Append to existing file
            existing_df = pd.read_parquet(self.file_path)
            combined_df = pd.concat([existing_df, df], ignore_index=True)
            combined_df.to_parquet(self.file_path, index=False)
        else:
            # Create new file
            df.to_parquet(self.file_path, index=False)


class DatabaseStorageBackend(StorageBackend):
    """Generic database storage backend (PostgreSQL, MySQL, etc.)."""
    
    def __init__(self, config, settings, spider):
        super().__init__(config, settings, spider)
        self.db_type = config.get('type', 'postgresql')
        self.connection_string = self._build_connection_string(config)
        self.table_name = config.get('table_name', 'scraped_data')
        
        # Lazy connection - connect when first used
        self.connection = None
    
    def _build_connection_string(self, config):
        """Build database connection string from configuration."""
        if self.db_type == 'postgresql':
            return (f"postgresql://{config['username']}:{config['password']}"
                   f"@{config['host']}:{config['port']}/{config['database']}")
        elif self.db_type == 'mysql':
            return (f"mysql://{config['username']}:{config['password']}"
                   f"@{config['host']}:{config['port']}/{config['database']}")
        else:
            raise ValueError(f"Unsupported database type: {self.db_type}")
    
    def store_batch(self, batch_data, spider):
        if not self.connection:
            self._connect()
        
        # This would be implemented with specific database library
        # For example, using SQLAlchemy or database-specific driver
        spider.logger.info(f"Would store {len(batch_data)} items to {self.db_type}")
        # Implementation would depend on the specific database library used
    
    def _connect(self):
        """Establish database connection."""
        # Implementation would depend on the specific database library
        pass
    
    def close(self):
        if self.connection:
            self.connection.close()


class CloudStorageBackend(StorageBackend):
    """Cloud storage backend (AWS S3, Google Cloud Storage, etc.)."""
    
    def __init__(self, config, settings, spider):
        super().__init__(config, settings, spider)
        self.cloud_provider = config.get('provider', 'aws')
        self.bucket_name = config.get('bucket_name')
        self.prefix = config.get('prefix', 'scraped_data')
        
    def store_batch(self, batch_data, spider):
        # Convert batch to appropriate format
        filename = f"{self.prefix}/{spider.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # Upload to cloud storage
        # Implementation would depend on the specific cloud provider SDK
        spider.logger.info(f"Would upload {len(batch_data)} items to {self.cloud_provider} bucket {self.bucket_name}")


# Utility functions for data storage
class StorageUtils:
    """Utility functions for data storage operations."""
    
    @staticmethod
    def validate_item_schema(item: Dict) -> bool:
        """Validate item against basic schema requirements."""
        required_fields = ['title', 'url']  # Basic requirements
        return all(field in item for field in required_fields)
    
    @staticmethod
    def generate_filename(spider_name: str, format: str, timestamp: bool = True) -> str:
        """Generate consistent filename for storage."""
        base_name = spider_name.replace(' ', '_').lower()
        
        if timestamp:
            timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
            return f"{base_name}_{timestamp_str}.{format}"
        else:
            return f"{base_name}_data.{format}"
    
    @staticmethod
    def ensure_directory(path: str):
        """Ensure directory exists, create if it doesn't."""
        Path(path).mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def compress_data(data: List[Dict], format: str = 'gzip') -> bytes:
        """Compress data for efficient storage."""
        import gzip
        import pickle
        
        serialized_data = pickle.dumps(data)
        
        if format == 'gzip':
            return gzip.compress(serialized_data)
        else:
            return serialized_data
    
    @staticmethod
    def calculate_storage_size(data: List[Dict]) -> Dict[str, int]:
        """Calculate storage size requirements for data."""
        import sys
        
        total_size = sum(sys.getsizeof(json.dumps(item)) for item in data)
        
        return {
            'total_items': len(data),
            'estimated_size_bytes': total_size,
            'estimated_size_kb': total_size / 1024,
            'estimated_size_mb': total_size / (1024 * 1024)
        }