#!/usr/bin/env python3
"""
测试脚本 - 验证 IP 画像服务是否正常工作
"""
import sys
import json
import time
from urllib import request, error


def test_api(base_url: str = "http://localhost:8080"):
    """测试 API 接口"""
    print("=" * 60)
    print("🧪 Testing IP Profile Service")
    print("=" * 60)
    print(f"Base URL: {base_url}")
    print()

    test_cases = [
        {
            "name": "Google DNS",
            "ip": "8.8.8.8",
            "expected_country": "US",
            "expected_cloud": "Google Cloud (GCP)"
        },
        {
            "name": "Cloudflare DNS",
            "ip": "1.1.1.1",
            "expected_country": "AU",
            "expected_cloud": "Cloudflare"
        },
        {
            "name": "China Alibaba Cloud",
            "ip": "47.95.47.95",
            "expected_country": "CN",
            "expected_cloud": "Alibaba Cloud"
        },
        {
            "name": "Tencent Cloud",
            "ip": "119.29.29.29",
            "expected_country": "CN",
            "expected_cloud": "Tencent Cloud"
        },
        {
            "name": "Baidu",
            "ip": "180.101.49.12",
            "expected_country": "CN",
            "expected_cloud": None
        }
    ]

    passed = 0
    failed = 0

    for i, test in enumerate(test_cases, 1):
        print(f"\n{i}. Testing: {test['name']}")
        print(f"   IP: {test['ip']}")

        try:
            url = f"{base_url}/api/v1/ip/{test['ip']}"
            start_time = time.time()

            with request.urlopen(url, timeout=10) as response:
                data = json.loads(response.read().decode())

            query_time = (time.time() - start_time) * 1000

            # 验证响应
            checks = []

            # 检查地理位置
            if data.get('location') and data['location'].get('country'):
                country = data['location']['country']
                if country == test['expected_country']:
                    checks.append(("✓ Country", f"{country} (expected: {test['expected_country']})"))
                else:
                    checks.append(("✗ Country", f"{country} (expected: {test['expected_country']})"))
            else:
                checks.append(("⚠ No location data", ""))

            # 检查云服务商
            cloud = data.get('cloud_provider')
            if cloud and cloud.get('provider'):
                provider = cloud['provider']
                if provider == test['expected_cloud']:
                    checks.append(("✓ Cloud provider", f"{provider} (confidence: {cloud['confidence']})"))
                else:
                    checks.append(("✗ Cloud provider", f"{provider} (expected: {test['expected_cloud']})"))
            elif test['expected_cloud'] is None:
                checks.append(("✓ Cloud provider", "Not cloud (expected)"))
            else:
                checks.append(("✗ Cloud provider", f"Not detected (expected: {test['expected_cloud']})"))

            # 检查ASN
            if data.get('asn') and data['asn'].get('asn'):
                checks.append(("✓ ASN", f"AS{data['asn']['asn']} ({data['asn']['organization']})"))
            else:
                checks.append(("⚠ No ASN data", ""))

            # 打印结果
            for status, detail in checks:
                print(f"   {status:20s} {detail}")

            print(f"   Query time: {query_time:.2f}ms")

            # 判断测试是否通过
            if all("✗" not in status for status, _ in checks):
                passed += 1
            else:
                failed += 1

        except Exception as e:
            print(f"   ✗ Error: {str(e)}")
            failed += 1

    # 总结
    print("\n" + "=" * 60)
    print("📊 Test Summary")
    print("=" * 60)
    total = passed + failed
    print(f"Total tests: {total}")
    print(f"✓ Passed: {passed}")
    print(f"✗ Failed: {failed}")
    print()

    if failed == 0:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠ {failed} test(s) failed")
        return 1


def test_health(base_url: str = "http://localhost:8080"):
    """测试健康检查接口"""
    print("\n" + "=" * 60)
    print("❤️  Testing health check")
    print("=" * 60)

    try:
        url = f"{base_url}/health"
        with request.urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode())

        print(f"Status: {data.get('status')}")
        print(f"Uptime: {data.get('uptime_seconds')} seconds")
        print()
        print("Database stats:")
        for key, value in data.get('stats', {}).items():
            print(f"  {key}: {value:,}")

        print("\n✓ Health check passed")
        return 0

    except Exception as e:
        print(f"✗ Health check failed: {str(e)}")
        return 1


def main():
    """主函数"""
    base_url = "http://localhost:8080"

    if len(sys.argv) > 1:
        base_url = sys.argv[1]

    print(f"Testing service at: {base_url}\n")

    # 先测试健康检查
    health_code = test_health(base_url)
    if health_code != 0:
        print("\n✗ Service is not healthy, aborting tests")
        return 1

    # 然后测试API
    api_code = test_api(base_url)

    # 最终状态
    if health_code == 0 and api_code == 0:
        print("\n" + "=" * 60)
        print("✅ All tests passed! Service is working correctly.")
        print("=" * 60)
        return 0
    else:
        print("\n" + "=" * 60)
        print("❌ Some tests failed. Please check the service.")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
