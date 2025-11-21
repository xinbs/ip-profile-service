#!/bin/bash
# 本地数据设置脚本
# 从本地克隆的 ip-location-db 项目复制数据文件

set -e

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

echo "====================================================="
echo "  IP Profile Service - 本地数据设置"
echo "====================================================="
echo ""

# 配置
LOCAL_IP_DB_PATH="/home/xinbs/code/ip-location-db"
DATA_DIR="./data"

# 检查本地 ip-location-db 项目是否存在
if [ ! -d "$LOCAL_IP_DB_PATH" ]; then
    print_error "本地 ip-location-db 项目未找到: $LOCAL_IP_DB_PATH"
    echo ""
    echo "请确保已克隆项目:"
    echo "  git clone https://github.com/sapics/ip-location-db.git $LOCAL_IP_DB_PATH"
    echo ""
    exit 1
fi

print_success "找到本地 ip-location-db 项目: $LOCAL_IP_DB_PATH"
echo ""

# 创建数据目录
mkdir -p "$DATA_DIR"

# =====================================================
# 选择数据类型
# =====================================================
echo "选择数据类型:"
echo "1) 国家级别数据 (推荐) - 文件小，加载快"
echo "2) 城市级别数据 - 更精确，文件大"
echo ""
read -p "请选择 [1-2] (默认: 1): " -r DATA_CHOICE

if [ "$DATA_CHOICE" = "2" ]; then
    USE_CITY_DATA=true
    print_info "已选择: 城市级别数据 (文件较大)"
else
    USE_CITY_DATA=false
    print_info "已选择: 国家级别数据"
fi

echo ""

# =====================================================
# 复制地理位置数据
# =====================================================
print_info "设置地理位置数据..."
echo ""

LOC_SOURCE_DIR="$LOCAL_IP_DB_PATH/dbip-country"
LOC_DEST_FILE="$DATA_DIR/dbip-country-ipv4.csv"

if [ "$USE_CITY_DATA" = true ]; then
    # 检查城市数据
    CITY_SOURCE_FILE="$LOCAL_IP_DB_PATH/dbip-city/dbip-city-ipv4.csv.gz"

    if [ -f "$CITY_SOURCE_FILE" ]; then
        print_info "检测到城市数据压缩文件，正在解压..."
        gunzip -c "$CITY_SOURCE_FILE" > "$DATA_DIR/dbip-city-ipv4.csv"
        LOC_SOURCE_DIR="$LOCAL_IP_DB_PATH/dbip-city"
        LOC_DEST_FILE="$DATA_DIR/dbip-city-ipv4.csv"
        print_success "城市数据已解压: $(du -h "$LOC_DEST_FILE" | cut -f1)"
    else
        print_warning "城市数据压缩文件未找到，将使用国家级别数据"
        print_info "如需城市数据，请下载: dbip-city-ipv4.csv.gz"
        print_info "路径: $LOCAL_IP_DB_PATH/dbip-city/"
        USE_CITY_DATA=false
    fi
fi

# 复制国家数据
if [ "$USE_CITY_DATA" = false ]; then
    if [ -f "$LOC_SOURCE_DIR/dbip-country-ipv4.csv" ]; then
        cp -f "$LOC_SOURCE_DIR/dbip-country-ipv4.csv" "$LOC_DEST_FILE"
        print_success "国家级别地理位置数据已复制"
        print_info "大小: $(du -h "$LOC_DEST_FILE" | cut -f1)"
    else
        print_error "国家级别数据文件未找到: $LOC_SOURCE_DIR/dbip-country-ipv4.csv"
        exit 1
    fi
fi

echo ""

# =====================================================
# 复制ASN数据
# =====================================================
print_info "设置ASN数据..."
echo ""

ASN_SOURCE_DIR="$LOCAL_IP_DB_PATH/asn"
ASN_DEST_FILE="$DATA_DIR/asn-ipv4.csv"

if [ -f "$ASN_SOURCE_DIR/asn-ipv4.csv" ]; then
    cp -f "$ASN_SOURCE_DIR/asn-ipv4.csv" "$ASN_DEST_FILE"
    print_success "ASN数据已复制"
    print_info "大小: $(du -h "$ASN_DEST_FILE" | cut -f1)"
else
    print_error "ASN数据文件未找到: $ASN_SOURCE_DIR/asn-ipv4.csv"
    exit 1
fi

echo ""

# =====================================================
# 复制IPv6数据（可选）
# =====================================================
print_info "检查IPv6数据..."
echo ""

read -p "是否复制IPv6数据？ (y/n，默认: n): " -r COPY_IPV6

if [ "$COPY_IPV6" = "y" ]; then
    # 复制IPv6地理位置数据
    if [ "$USE_CITY_DATA" = true ] && [ -f "$LOCAL_IP_DB_PATH/dbip-city/dbip-city-ipv6.csv.gz" ]; then
        gunzip -c "$LOCAL_IP_DB_PATH/dbip-city/dbip-city-ipv6.csv.gz" > "$DATA_DIR/dbip-city-ipv6.csv"
        print_success "IPv6城市数据已解压"
    elif [ -f "$LOCAL_IP_DB_PATH/dbip-country/dbip-country-ipv6.csv" ]; then
        cp -f "$LOCAL_IP_DB_PATH/dbip-country/dbip-country-ipv6.csv" "$DATA_DIR/dbip-country-ipv6.csv"
        print_success "IPv6国家数据已复制"
    else
        print_warning "IPv6地理位置数据未找到"
    fi

    # 复制IPv6 ASN数据
    if [ -f "$LOCAL_IP_DB_PATH/asn/asn-ipv6.csv" ]; then
        cp -f "$LOCAL_IP_DB_PATH/asn/asn-ipv6.csv" "$DATA_DIR/asn-ipv6.csv"
        print_success "IPv6 ASN数据已复制"
    else
        print_warning "IPv6 ASN数据未找到"
    fi
else
    print_info "跳过IPv6数据"
fi

echo ""

# =====================================================
# 验证数据
# =====================================================
print_info "验证数据文件..."
echo ""

missing_files=0

for file in "$LOC_DEST_FILE" "$ASN_DEST_FILE"; do
    if [ -f "$file" ]; then
        lines=$(wc -l < "$file" | tr -d ' ')
        size=$(du -h "$file" | cut -f1)
        print_success "$(basename $file) - ${lines} 行, ${size}"
    else
        print_error "文件不存在: $file"
        missing_files=$((missing_files + 1))
    fi
done

echo ""

# =====================================================
# 完成
# =====================================================
if [ $missing_files -eq 0 ]; then
    echo "====================================================="
    print_success "数据设置完成！"
    echo "====================================================="
    echo ""
    print_info "数据位置: $DATA_DIR"
    echo ""
    print_info "使用方法:"
    echo "  1) 启动服务: python -m app.main"
    echo "  2) 访问Web: http://localhost:8080"
    echo "  3) 查看API文档: http://localhost:8080/docs"
    echo ""
    echo "====================================================="
else
    print_error "数据设置失败，有 $missing_files 个文件缺失"
    exit 1
fi
