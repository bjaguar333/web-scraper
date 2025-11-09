#!/usr/bin/env python3
import os
import json

def setup_project_structure():
    """Create folder structure for all websites"""
    
    websites = [
        # E-commerce
        'amazon', 'newegg', 'walmart', 'ebay', 'aliexpress', 'zalando', 'asos', 'shein',
        'etsy', 'sephora', 'cultbeauty', 'loreal', 'charlottetilbury', 'fentybeauty',
        'barnesandnoble', 'bookshop', 'thriftbooks', 'bhphotovideo', 'wayfair', 'ikea',
        'lego', 'staples', 'chewy', 'petco', 'petsmart',
        
        # Travel
        'airbnb', 'uber', 'ubereats', 'booking', 'zillow', 'discovercars', 'autoslash',
        'rentalcars',
        
        # Food/Restaurants
        'doordash', 'grubhub', 'mejuri', 'pinchofyum', 'budgetbytes', 'smittenkitchen',
        'damndelicious', 'simplyrecipes', 'minimalistbaker', 'halfbakedharvest',
        'joythebaker', 'foodiecrush', 'kingarthurbaking', 'thekitchn', 'loveandlemons',
        'thepioneerwoman', 'food52', 'allrecipes', 'dishoom', 'osteriafrancescana',
        'gaggan', 'noma',
        
        # Misc
        'pcpartpicker', 'originpc', 'zola', 'theknot', 'weddingwire',
        'instacart', 'iherb', 'fast-growing-trees', 'thesill', 'naturehills',
        'bloomscape', 'burpee', 'johnnyseeds', 'charlottesweb', 'joyorganics',
        'lazarusnaturals', 'plainjane', 'thrivemarket', 'dutchie', 'eaze',
        'speedgreens', 'seedsupreme', 'royalqueenseeds', 'ilgm', 'homegrowncannabis',
        'provenskincare', 'functionofbeauty', 'credobeauty', 'sokoglam', 'lush',
        'thebodyshop', 'abebooks', 'chronora', 'apmex', 'jmbullion', 'drinktrade'
    ]
    
    # Create data folders
    for site in websites:
        os.makedirs(f'data/{site}', exist_ok=True)
        os.makedirs(f'logs/{site}', exist_ok=True)
    
    print("Folder structure created successfully!")

if __name__ == "__main__":
    setup_project_structure()