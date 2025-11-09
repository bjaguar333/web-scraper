#!/usr/bin/env python3
import os
import sys
import subprocess
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed

def run_spider(spider_name):
    """Run a single spider"""
    cmd = [
        'scrapy', 'crawl', spider_name,
        '-s', f'LOG_FILE=logs/{spider_name}/scrapy.log'
    ]
    
    print(f"Starting spider: {spider_name}")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        if result.returncode == 0:
            print(f"✅ {spider_name} completed successfully")
            return True
        else:
            print(f"❌ {spider_name} failed: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print(f"⏰ {spider_name} timed out")
        return False
    except Exception as e:
        print(f"💥 {spider_name} error: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Run web scrapers')
    parser.add_argument('--category', choices=['all', 'ecommerce', 'travel', 'food', 'misc'], 
                       default='all', help='Category of spiders to run')
    parser.add_argument('--spiders', nargs='+', help='Specific spiders to run')
    parser.add_argument('--max-workers', type=int, default=3, help='Max concurrent spiders')
    
    args = parser.parse_args()
    
    # Define spiders by category
    categories = {
        'ecommerce': ['amazon', 'walmart', 'ebay', 'etsy', 'newegg'],
        'travel': ['airbnb', 'booking', 'uber', 'ubereats'],
        'food': ['allrecipes', 'food52', 'pinchofyum', 'budgetbytes'],
        'misc': ['zillow', 'pcpartpicker', 'sephora', 'wayfair']
    }
    
    if args.spiders:
        spiders_to_run = args.spiders
    elif args.category == 'all':
        spiders_to_run = [spider for category in categories.values() for spider in category]
    else:
        spiders_to_run = categories.get(args.category, [])
    
    print(f"Running {len(spiders_to_run)} spiders with {args.max_workers} workers...")
    
    # Run spiders with limited concurrency
    with ProcessPoolExecutor(max_workers=args.max_workers) as executor:
        futures = {executor.submit(run_spider, spider): spider for spider in spiders_to_run}
        
        results = {'success': 0, 'failed': 0}
        for future in as_completed(futures):
            spider_name = futures[future]
            if future.result():
                results['success'] += 1
            else:
                results['failed'] += 1
    
    print(f"\n📊 Results: {results['success']} successful, {results['failed']} failed")

if __name__ == "__main__":
    main()