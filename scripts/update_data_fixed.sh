#!/bin/bash
# 数据更新脚本（修复版）
# 使用稳定的CDN地址下载IP地理位置和ASN数据

set -e

echo "====================================================="
echo "🔄 IP Database Update Script (Fixed)"
echo "====================================================="
echo ""

# 配置
# - 地理位置数据：使用 unpkg.com (npm官方CDN，更稳定)
# - ASN数据：使用 jsDelivr (GitHub CDN，支持GeoLite2)
GEO_BASE_URL="https://unpkg.com/@ip-location-db"
ASN_BASE_URL="https://cdn.jsdelivr.net/gh/sapics/ip-location-db@master"
DATA_DIR="./data"

# 创建数据目录
mkdir -p "$DATA_DIR"

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# 检查curl
check_curl() {
    if ! command -v curl &> /dev/null; then
        print_error "curl 未安装，请先安装 curl"
        exit 1
    fi
}

check_curl

# 备份旧数据
# 备份旧数据
BAK_DIR="./data/backup"
if ls "$DATA_DIR"/*.csv >/dev/null 2>&1; then
    echo "📦 备份现有数据..."
    rm -rf "$BAK_DIR"
    mkdir -p "$BAK_DIR"
    cp -f "$DATA_DIR"/*.csv "$DATA_DIR"/*.gz "$BAK_DIR/" 2>/dev/null || true
    print_success "备份已更新: $BAK_DIR"
    echo ""
fi

# 下载数据函数
download_file() {
    local url="$1"
    local dest="$2"
    local desc="$3"

    echo "  下载: $desc"
    echo "  URL: $url"

    if curl -sSfL --connect-timeout 10 --max-time 300 "$url" -o "$dest.tmp"; then
        mv -f "$dest.tmp" "$dest"
        print_success "  ✓ 下载成功: $(basename $dest)"
        return 0
    else
        print_error "  ✗ 下载失败: $desc"
        rm -f "$dest.tmp"
        return 1
    fi
}

# =====================================================
# 选择数据类型
# =====================================================
echo "请选择数据类型:"
echo "1) 国家级别数据 (推荐) - 文件小 (~11MB)，加载快"
echo "2) 城市级别数据 - 更精确，文件大 (~500MB 压缩)"
echo "3) 全部下载 (国家 + 城市) - 适用于需要完整数据的场景"
echo ""

if [ -z "$DATA_CHOICE" ]; then
    read -p "请选择 [1-3] (默认: 1): " -r DATA_CHOICE
else
    echo "使用环境变量 DATA_CHOICE: $DATA_CHOICE"
fi

DOWNLOAD_COUNTRY=false
DOWNLOAD_CITY=false

case "$DATA_CHOICE" in
    2)
        DOWNLOAD_CITY=true
        print_info "已选择: 城市级别数据 (dbip-city)"
        ;;
    3)
        DOWNLOAD_COUNTRY=true
        DOWNLOAD_CITY=true
        print_info "已选择: 全部数据 (dbip-country + dbip-city)"
        ;;
    *)
        DOWNLOAD_COUNTRY=true
        print_info "已选择: 国家级别数据 (dbip-country)"
        ;;
esac

echo ""

# =====================================================
# 下载地理位置数据
# =====================================================
print_info "下载地理位置数据..."
echo ""

if [ "$DOWNLOAD_CITY" = true ]; then
    # 城市数据 - 使用 unpkg CDN (npm官方镜像，下载稳定)
    URL="$GEO_BASE_URL/dbip-city/dbip-city-ipv4.csv.gz"
    DEST="$DATA_DIR/dbip-city-ipv4.csv.gz"

    if download_file "$URL" "$DEST" "城市级IPv4数据"; then
        # 解压
        print_info "  解压中..."
        if gunzip -c "$DEST" > "$DATA_DIR/dbip-city-ipv4.csv" 2>/dev/null; then
            rm -f "$DEST"
            print_info "  解压后大小: $(du -h "$DATA_DIR/dbip-city-ipv4.csv" | cut -f1)"
        else
            print_error "  解压失败"
            exit 1
        fi
    fi
fi

if [ "$DOWNLOAD_COUNTRY" = true ]; then
    # 国家数据 - 使用 unpkg CDN (更稳定)
    URL="$GEO_BASE_URL/dbip-country/dbip-country-ipv4.csv"
    DEST="$DATA_DIR/dbip-country-ipv4.csv"

    download_file "$URL" "$DEST" "国家IPv4数据"
fi

echo ""

# =====================================================
# 下载ASN数据
# =====================================================
print_info "下载ASN数据..."
echo ""
print_info "  使用更准确的 GeoLite2 ASN 数据（包含Google Cloud等云服务商）"

# 使用 GeoLite2 ASN 数据（包含完整的云服务商ASN信息）
URL="$ASN_BASE_URL/geolite2-asn/geolite2-asn-ipv4.csv"
DEST="$DATA_DIR/geolite2-asn-ipv4.csv"

download_file "$URL" "$DEST" "GeoLite2 ASN IPv4数据"

echo ""

# =====================================================
# 下载IPv6数据（可选）
# =====================================================
print_info "下载IPv6数据（可选）..."
echo ""

if [ -z "$DOWNLOAD_IPV6" ]; then
    read -p "是否下载IPv6数据？ (y/n，默认: n): " -r DOWNLOAD_IPV6
else
    echo "使用环境变量 DOWNLOAD_IPV6: $DOWNLOAD_IPV6"
fi

if [ "$DOWNLOAD_IPV6" = "y" ]; then
    if [ "$DOWNLOAD_CITY" = true ]; then
        # IPv6城市数据
        URL="$GEO_BASE_URL/dbip-city/dbip-city-ipv6.csv.gz"
        DEST="$DATA_DIR/dbip-city-ipv6.csv.gz"

        if download_file "$URL" "$DEST" "IPv6城市数据"; then
            print_info "  解压中..."
            gunzip -c "$DEST" > "$DATA_DIR/dbip-city-ipv6.csv"
            rm -f "$DEST"
        fi
    fi
    
    if [ "$DOWNLOAD_COUNTRY" = true ]; then
        # IPv6国家数据
        URL="$GEO_BASE_URL/dbip-country/dbip-country-ipv6.csv"
        DEST="$DATA_DIR/dbip-country-ipv6.csv"

        download_file "$URL" "$DEST" "IPv6国家数据"
    fi

    # IPv6 ASN数据 (GeoLite2)
    URL="$ASN_BASE_URL/geolite2-asn/geolite2-asn-ipv6.csv"
    DEST="$DATA_DIR/geolite2-asn-ipv6.csv"

    download_file "$URL" "$DEST" "GeoLite2 ASN IPv6数据"
else
    print_info "跳过IPv6数据"
fi

echo ""

# =====================================================
# 验证下载
# =====================================================
print_info "验证下载的文件..."
echo ""

success_count=0
total_count=0

for file in "$DATA_DIR"/*.csv; do
    if [ -f "$file" ]; then
        total_count=$((total_count + 1))
        lines=$(wc -l < "$file" | tr -d ' ')
        size=$(du -h "$file" | cut -f1)
        print_success "$(basename $file) - ${lines} 行, ${size}"
        success_count=$((success_count + 1))
    fi
done

echo ""

# =====================================================
# 完成
# =====================================================
if [ $success_count -eq $total_count ] && [ $total_count -gt 0 ]; then
    echo "====================================================="
    print_success "数据下载完成！"
    echo "====================================================="
    echo ""
    print_info "数据位置: $DATA_DIR"
    echo ""
    print_info "下一步:"
    echo "  1) 启动服务: python -m app.main"
    echo "  2) 访问界面: http://localhost:8080"
    echo "  3) API文档: http://localhost:8080/docs"
    echo ""
    echo " "
else
    print_error "下载失败，部分文件缺失"
    exit 1
fi
