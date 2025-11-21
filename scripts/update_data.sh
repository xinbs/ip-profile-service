#!/bin/bash
# 数据更新脚本
# 从 ip-location-db 项目下载最新的IP地理位置和ASN数据

set -e  # 遇到错误立即退出

# 配置
echo "=============================================="
echo "🔄 IP Database Update Script"
echo "=============================================="

BASE_URL="https://cdn.jsdelivr.net/npm/@ip-location-db"
DATA_DIR="./data"
BAK_DIR="./data/backup_$(date +%Y%m%d_%H%M%S)"

# 创建数据目录
mkdir -p "$DATA_DIR"

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# 检查命令是否存在
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 is not installed. Please install it first."
        exit 1
    fi
}

check_command curl

# 备份旧数据（如果存在）
if [ -f "$DATA_DIR/dbip-country-ipv4.csv" ] || [ -f "$DATA_DIR/asn-ipv4.csv" ]; then
    echo "📦 Backing up existing data..."
    mkdir -p "$BAK_DIR"
    cp -f "$DATA_DIR"/*.csv "$BAK_DIR/" 2>/dev/null || true
    print_success "Backup created at $BAK_DIR"
fi

# 下载数据
echo ""
echo "📥 Downloading data from $BASE_URL..."
echo ""

# 1. 下载国家级别数据（country level，文件较小，适合快速测试）
echo "1. Downloading country-level location data..."
COUNTRY_URL="$BASE_URL/dbip-country/db/dbip-country-ipv4.csv"
echo "   URL: $COUNTRY_URL"
if curl -sSfL "$COUNTRY_URL" -o "$DATA_DIR/dbip-country-ipv4.csv.tmp"; then
    mv -f "$DATA_DIR/dbip-country-ipv4.csv.tmp" "$DATA_DIR/dbip-country-ipv4.csv"
    print_success "✓ dbip-country-ipv4.csv"
else
    print_error "Failed to download country data"
    exit 1
fi
echo ""

# 2. 下载ASN数据（运营商信息）
echo "2. Downloading ASN data..."
ASN_URL="$BASE_URL/asn-country/asn-ipv4.csv"
echo "   URL: $ASN_URL"
if curl -sSfL "$ASN_URL" -o "$DATA_DIR/asn-ipv4.csv.tmp"; then
    mv -f "$DATA_DIR/asn-ipv4.csv.tmp" "$DATA_DIR/asn-ipv4.csv"
    print_success "✓ asn-ipv4.csv"
else
    print_error "Failed to download ASN data"
    exit 1
fi
echo ""

# 3. 可选：下载城市级数据（文件较大，约2GB）
echo "3. Downloading city-level location data..."
read -p "   City data is large (~2GB). Download it? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    CITY_URL="$BASE_URL/dbip-city/db/dbip-city-ipv4.csv.gz"
    echo "   URL: $CITY_URL"
    if curl -sSfL "$CITY_URL" | gunzip > "$DATA_DIR/dbip-city-ipv4.csv.tmp" 2>/dev/null; then
        mv -f "$DATA_DIR/dbip-city-ipv4.csv.tmp" "$DATA_DIR/dbip-city-ipv4.csv"
        print_success "✓ dbip-city-ipv4.csv (gunzipped)"
    else
        print_warning "Failed to download city data, using country data instead"
    fi
else
    print_warning "Skipped city data download"
fi
echo ""

# 4. 下载IPv6数据（可选）
echo "4. Downloading IPv6 data..."
read -p "   IPv6 data is optional. Download it? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "   Downloading IPv6 country data..."
    if curl -sSfL "$BASE_URL/dbip-country/db/dbip-country-ipv6.csv" -o "$DATA_DIR/dbip-country-ipv6.csv.tmp" 2>/dev/null; then
        mv -f "$DATA_DIR/dbip-country-ipv6.csv.tmp" "$DATA_DIR/dbip-country-ipv6.csv"
        print_success "✓ dbip-country-ipv6.csv"
    else
        print_warning "Failed to download IPv6 country data"
    fi

    echo "   Downloading IPv6 ASN data..."
    if curl -sSfL "$BASE_URL/asn-country/asn-ipv6.csv" -o "$DATA_DIR/asn-ipv6.csv.tmp" 2>/dev/null; then
        mv -f "$DATA_DIR/asn-ipv6.csv.tmp" "$DATA_DIR/asn-ipv6.csv"
        print_success "✓ asn-ipv6.csv"
    else
        print_warning "Failed to download IPv6 ASN data"
    fi
else
    print_warning "Skipped IPv6 data download"
fi
echo ""

# 校验文件
echo "🔍 Verifying downloaded files..."
for file in "$DATA_DIR"/*.csv; do
    if [ -f "$file" ]; then
        lines=$(wc -l < "$file" | tr -d ' ')
        size=$(du -h "$file" | cut -f1)
        print_success "$(basename $file) - ${lines} lines, ${size}"
    fi
done
echo ""

# 创建符号链接（可选：使用城市数据替代国家数据）
if [ -f "$DATA_DIR/dbip-city-ipv4.csv" ]; then
    echo "🎯 Using city-level data (higher accuracy)"
    ln -sf dbip-city-ipv4.csv "$DATA_DIR/dbip-country-ipv4.csv"
else
    echo "🎯 Using country-level data (lighter, faster)"
fi
echo ""

# 打印完成信息
echo "=============================================="
print_success "Data update completed successfully!"
echo "=============================================="
echo ""
echo "📂 Data directory: $DATA_DIR"
echo ""
echo "🚀 To start the service:"
echo "   python -m app.main"
echo "   # or"
echo "   uvicorn app.main:app --host 0.0.0.0 --port 8080 --reload"
echo ""
echo "🌐 API documentation:"
echo "   http://localhost:8080/docs"
echo ""

# 检查文件是否存在
missing=0
for file in "dbip-country-ipv4.csv" "asn-ipv4.csv"; do
    if [ ! -f "$DATA_DIR/$file" ]; then
        print_error "Required file missing: $file"
        missing=$((missing + 1))
    fi
done

if [ $missing -eq 0 ]; then
    print_success "All required files are present!"
    echo ""
    exit 0
else
    print_error "Some required files are missing!"
    exit 1
fi
