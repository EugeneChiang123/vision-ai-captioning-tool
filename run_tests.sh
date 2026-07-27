#!/bin/bash

# Vision AI Captioning Tool - Test Runner
echo "🧪 Running Vision AI Captioning Tool Test Suite"
echo "================================================"

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Install test dependencies if needed
echo "🔧 Installing test dependencies..."
pip install -q pytest pytest-mock pytest-cov

echo ""
echo "🚀 Running tests..."
echo ""

# Run different test categories
echo "1️⃣ Running Unit Tests..."
pytest tests/ -m "unit" -v

echo ""
echo "2️⃣ Running Integration Tests..."
pytest tests/ -m "integration" -v

echo ""
echo "3️⃣ Running All Tests with Coverage..."
pytest tests/ --cov=. --cov-report=term-missing --cov-report=html:htmlcov

echo ""
echo "4️⃣ Quick Test Summary..."
pytest tests/ --tb=line -q

echo ""
echo "✅ Test run complete!"
echo ""
echo "📊 Coverage report saved to: htmlcov/index.html"
echo "🔍 Open htmlcov/index.html in your browser to view detailed coverage"