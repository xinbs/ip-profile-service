#!/usr/bin/env python3
"""
使用示例 - 如何使用 IP 画像查询库
"""

from app.database import IPDatabase
from app.cloud_detector import cloud_detector


def example_basic_query():
    """示例 1: 基本查询"""
    print("=" * 60)
    print("示例 1: 基本查询")
    print("=" * 60)

    # 创建数据库实例
    db = IPDatabase()

    # 加载数据（注意：这里假设数据文件已存在）
    print("加载数据...")
    db.load_location_data("data/dbip-country-ipv4.csv")
    db.load_asn_data("data/asn-ipv4.csv")

    # 查询单个IP
    ip = "8.8.8.8"
    result = db.query(ip)

    print(f"\n查询 IP: {ip}")
    print(f"地理位置: {result['location']}")
    print(f"ASN信息: {result['asn']}")

    # 识别云服务商
    if result['asn']:
        asn = result['asn'].asn
        org = result['asn'].organization
        cloud = cloud_detector.detect(asn=asn, org_name=org)
        if cloud:
            print(f"云服务商: {cloud['name']} (置信度: {cloud['confidence']})")


def example_batch_query():
    """示例 2: 批量查询"""
    print("\n" + "=" * 60)
    print("示例 2: 批量查询")
    print("=" * 60)

    db = IPDatabase()
    db.load_location_data("data/dbip-country-ipv4.csv")
    db.load_asn_data("data/asn-ipv4.csv")

    ips = ["8.8.8.8", "1.1.1.1", "114.114.114.114", "119.29.29.29"]

    print("\n批量查询:")
    for ip in ips:
        result = db.query(ip)
        print(f"\nIP: {ip}")
        if result['location']:
            print(f"  国家: {result['location'].country}")
        if result['asn']:
            print(f"  运营商: {result['asn'].organization}")


def example_filter_cloud_ips():
    """示例 3: 筛选云服务商IP"""
    print("\n" + "=" * 60)
    print("示例 3: 筛选云服务商IP")
    print("=" * 60)

    db = IPDatabase()
    db.load_location_data("data/dbip-country-ipv4.csv")
    db.load_asn_data("data/asn-ipv4.csv")

    test_ips = [
        "8.8.8.8",        # Google Cloud
        "47.95.47.95",    # Alibaba Cloud
        "119.29.29.29",   # Tencent Cloud
        "114.114.114.114" # Not cloud (China Telecom DNS)
    ]

    print("\n筛选云服务商IP:")
    for ip in test_ips:
        result = db.query(ip)

        if result['asn']:
            asn = result['asn'].asn
            org = result['asn'].organization
            cloud = cloud_detector.detect(asn=asn, org_name=org)

            if cloud:
                print(f"  ☁️  {ip:15s} -> {cloud['name']:<20s} (置信度: {cloud['confidence']})")
            else:
                print(f"  🖥️  {ip:15s} -> {org}")


def example_stats():
    """示例 4: 获取统计信息"""
    print("\n" + "=" * 60)
    print("示例 4: 数据库统计")
    print("=" * 60)

    db = IPDatabase()
    db.load_location_data("data/dbip-country-ipv4.csv")
    db.load_asn_data("data/asn-ipv4.csv")

    stats = db.get_stats()

    print("\n数据库统计:")
    for key, value in stats.items():
        print(f"  {key}: {value:,}")


def example_as_library():
    """示例 5: 作为库使用"""
    print("\n" + "=" * 60)
    print("示例 5: 作为库使用")
    print("=" * 60)

    # 初始化（只需执行一次）
    db = IPDatabase()
    print("加载数据库...")
    db.load_location_data("data/dbip-country-ipv4.csv")
    db.load_asn_data("data/asn-ipv4.csv")

    # 多次查询
    print("\n开始查询:")
    ips = ["8.8.8.8", "1.1.1.1", "47.95.47.95", "114.114.114.114"]

    for ip in ips:
        start = time.time()
        result = db.query(ip)
        elapsed = (time.time() - start) * 1000

        print(f"\nIP: {ip} (查询时间: {elapsed:.3f}ms)")

        if result['location']:
            loc = result['location']
            print(f"  位置: {loc.country} - {loc.region} - {loc.city}")

        if result['asn']:
            asn = result['asn']
            print(f"  ASN: AS{asn.asn} - {asn.organization}")

            # 检查是否是云服务商
            cloud = cloud_detector.detect(asn=asn.asn, org_name=asn.organization)
            if cloud:
                print(f"  云服务商: {cloud['name']} ✓")


if __name__ == "__main__":
    import time

    print("=" * 60)
    print("IP Profile Service - 使用示例")
    print("=" * 60)
    print("\n这些示例展示了如何使用 IP 画像查询库。\n")

    try:
        # 示例 1: 基本查询
        example_basic_query()

        # 示例 2: 批量查询
        example_batch_query()

        # 示例 3: 筛选云服务商IP
        example_filter_cloud_ips()

        # 示例 4: 统计信息
        example_stats()

        # 示例 5: 作为库使用
        example_as_library()

    except FileNotFoundError as e:
        print(f"\n❌ 错误: {e}")
        print("\n请先下载数据文件:")
        print("  ./scripts/update_data.sh")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        raise
