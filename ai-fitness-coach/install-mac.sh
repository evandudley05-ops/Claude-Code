#!/bin/bash

# AI Fitness Coach - Mac Installation Script
# This script installs all dependencies and sets up the application

set -e

echo "=========================================="
echo "   AI Fitness Coach - Mac Installer"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running on macOS
if [[ "$OSTYPE" != "darwin"* ]]; then
    echo -e "${RED}Error: This script is for macOS only.${NC}"
    exit 1
fi

echo -e "${YELLOW}Step 1: Checking prerequisites...${NC}"

# Check for Homebrew
if ! command -v brew &> /dev/null; then
    echo "Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi
echo -e "${GREEN}✓ Homebrew installed${NC}"

# Check for Node.js
if ! command -v node &> /dev/null; then
    echo "Installing Node.js..."
    brew install node
fi
echo -e "${GREEN}✓ Node.js $(node --version) installed${NC}"

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "Installing Python..."
    brew install python
fi
echo -e "${GREEN}✓ Python $(python3 --version) installed${NC}"

echo ""
echo -e "${YELLOW}Step 2: Setting up Backend...${NC}"

cd "$(dirname "$0")"
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

echo -e "${GREEN}✓ Backend dependencies installed${NC}"

# Create .env file if it doesn't exist
if [ ! -f "../.env" ]; then
    cp ../.env.example ../.env
    echo -e "${YELLOW}⚠ Created .env file - please add your API keys${NC}"
fi

cd ..

echo ""
echo -e "${YELLOW}Step 3: Setting up Frontend...${NC}"

cd frontend

# Install Node dependencies
npm install

echo -e "${GREEN}✓ Frontend dependencies installed${NC}"

echo ""
echo -e "${YELLOW}Step 4: Building the application...${NC}"

# Build the frontend
npm run build

echo -e "${GREEN}✓ Application built successfully${NC}"

echo ""
echo "=========================================="
echo -e "${GREEN}   Installation Complete!${NC}"
echo "=========================================="
echo ""
echo "To run the application:"
echo ""
echo "  1. First, configure your .env file with:"
echo "     - ANTHROPIC_API_KEY (required for AI features)"
echo "     - Garmin credentials (optional)"
echo "     - Apple Calendar credentials (optional)"
echo ""
echo "  2. Start the backend server:"
echo "     cd backend && source venv/bin/activate && python main.py"
echo ""
echo "  3. In a new terminal, start the frontend:"
echo "     cd frontend && npm run dev"
echo ""
echo "  Or use the start script:"
echo "     ./start-app.sh"
echo ""
