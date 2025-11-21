#!/bin/bash
# 快速开始脚本 - 一键启动 IP 画像服务

set -e

echo "=============================================="
echo "🚀 IP Profile Service - Quick Start"
echo "=============================================="
echo ""

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"
echo ""

# 安装依赖
echo "📦 Installing dependencies..."
pip install -r requirements.txt
echo ""

# 检查数据文件
if [ ! -f "data/dbip-country-ipv4.csv" ] || [ ! -f "data/asn-ipv4.csv" ]; then
    echo "📥 Data files not found. Downloading..."
    echo ""
    ./scripts/update_data_fixed.sh
    echo ""
else
    echo "✓ Data files already exist"
    echo ""
fi

# 启动服务
echo "🌟 Starting server..."
echo ""
echo "   API will be available at: http://localhost:8080"
echo "   API documentation: http://localhost:8080/docs"
echo "   Press Ctrl+C to stop"
echo ""

# 启动服务
python -m app.main
