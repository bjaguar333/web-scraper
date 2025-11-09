#!/bin/bash

echo "Setting up web scraper project..."

# Create virtual environment
python3 -m venv scraper_env
source scraper_env/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Setup folder structure
python scripts/setup_folders.py

echo "Project setup complete!"
echo "To run all spiders: python scripts/run_all_spiders.py"
echo "To run specific category: python scripts/run_all_spiders.py --category ecommerce"
echo "To run specific spiders: python scripts/run_all_spiders.py --spiders amazon walmart"