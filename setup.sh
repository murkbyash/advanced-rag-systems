#!/bin/bash

# Advanced RAG System Setup Script
# This script helps you set up the project quickly

set -e

echo "🚀 Advanced RAG System - Setup Script"
echo "======================================"
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.10"

if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python 3.10+ required. Found: $python_version"
    exit 1
fi
echo "✅ Python version: $python_version"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "⚠️  Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✅ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Create .env file
echo "Setting up environment configuration..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your MISTRAL_API_KEY"
    echo "   Get your API key from: https://console.mistral.ai/"
else
    echo "⚠️  .env file already exists"
fi
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p uploads chroma_db
echo "✅ Directories created"
echo ""

echo "======================================"
echo "✅ Setup Complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env and add your MISTRAL_API_KEY"
echo "2. Activate the virtual environment: source venv/bin/activate"
echo "3. Start the API: python api.py"
echo "4. In another terminal, start Streamlit: streamlit run app.py"
echo ""
echo "Or use Docker:"
echo "docker-compose up -d"
echo ""
echo "Happy coding! 🚀"
