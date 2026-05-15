#!/bin/bash
# ─────────────────────────────────────────────
# EC2 Setup Script
# Run this on a fresh Amazon Linux 2023 / Ubuntu EC2 instance
# to install everything needed for the AWS MCP Server.
# ─────────────────────────────────────────────

set -e

echo "=========================================="
echo "  AWS MCP Server - EC2 Setup"
echo "=========================================="

# Update system
echo "[1/6] Updating system packages..."
if command -v yum &> /dev/null; then
    sudo yum update -y
    sudo yum install -y python3.11 python3.11-pip git
elif command -v apt &> /dev/null; then
    sudo apt update && sudo apt upgrade -y
    sudo apt install -y python3.11 python3.11-venv python3-pip git
fi

# Create project directory
echo "[2/6] Creating project directory..."
mkdir -p ~/aws-mcp-server
cd ~/aws-mcp-server

# Create virtual environment
echo "[3/6] Setting up Python virtual environment..."
python3.11 -m venv venv || python3 -m venv venv
source venv/bin/activate

# Install dependencies
echo "[4/6] Installing Python dependencies..."
pip install --upgrade pip
pip install mcp boto3 python-dotenv uvicorn starlette

# Create .env file
echo "[5/6] Creating environment config..."
cat > .env << 'EOF'
AWS_REGION=us-east-1
MCP_TRANSPORT=sse
EOF

echo "[6/6] Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Copy server.py to ~/aws-mcp-server/"
echo "  2. Run: source venv/bin/activate"
echo "  3. Run: python server.py"
echo "  4. Server will start on port 8080"
echo ""
echo "Make sure your EC2 security group allows inbound TCP port 8080"
