#!/bin/bash

echo "Installing required system packages..."
sudo apt update
sudo apt install -y python3 python3-pip python3-venv

echo "Creating virtual environment..."
python3 -m venv scraper_env

echo "Activating virtual environment..."
source scraper_env/bin/activate

echo "Upgrading pip and installing dependencies..."
pip install --upgrade pip
pip install scrapy scrapy-playwright fake-useragent pandas python-dotenv

echo "Installing Playwright browsers..."
playwright install chromium

echo "Creating project structure..."
# Create necessary __init__.py files
touch web_scraper/__init__.py
touch web_scraper/spiders/__init__.py

# Run the folder setup
python3 scripts/setup_folders.py

echo "=== SETUP COMPLETE ==="
echo "To activate the environment: source scraper_env/bin/activate"
echo "To test: scrapy crawl test"
