#!/usr/bin/env python3
"""
高性能批量IP查询脚本
支持处理大规模IP列表，流式输出结果
"""
import sys
import csv
import time
import argparse
from pathlib import Path
from typing import TextIO

# 添加到Python路径
sys.path.insert(0, str(Path(__file__).parent))

from app.database import IPDatabase
from app.cloud_detector import cloud_detector


class BatchProcessor:
    """批量处理器"""

    def __init__(self):
        self.db = IPDatabase()
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'cloud_ips': 0
        }
        self.start_time = time.time()

    def load_database(self):
        """加载数据库"""
        print("=" * 60)
        print("📊 Loading IP Database...")
        print("=" * 60)

        db_path = Path("data/dbip-country-ipv4.csv")
        asn_path = Path("data/asn-ipv4.csv")

        if not db_path.exists():
            print(f"❌ Error: Database file not found: {db_path}")
            print("\nPlease download data first:")
            print("  ./scripts/update_data.sh")
            sys.exit(1)

        if not asn_path.exists():
            print(f"❌ Error: ASN file not found: {asn_path}")
            sys.exit(1)

        print(f"Loading location data from {db_path}...")
        self.db.load_location_data(str(db_path))

        print(f"Loading ASN data from {asn_path}...")
        self.db.load_asn_data(str(asn_path))

        print()
        print("✓ Database loaded successfully!")
        print()

    def query_single(self, ip: str):
        """查询单个IP"""
        try:
            result = self.db.query(ip)

            location = result['location']
            asn = result['asn']

            # 识别云服务商
            cloud_provider = None
            confidence = None
            if asn:
                cloud = cloud_detector.detect(
                    asn=asn.asn,
                    org_name=asn.organization
                )
                if cloud:
                    cloud_provider = cloud['name']
                    confidence = cloud['confidence']
                    self.stats['cloud_ips'] += 1

            return {
                'ip': ip,
                'country': location.country if location else None,
                'region': location.region if location else None,
                'city': location.city if location else None,
                'asn': asn.asn if asn else None,
                'organization': asn.organization if asn else None,
                'isp': asn.isp if asn else None,
                'cloud_provider': cloud_provider,
                'confidence': confidence,
                'success': True
            }

        except Exception as e:
            self.stats['failed'] += 1
            return {
                'ip': ip,
                'error': str(e),
                'success': False
            }

    def process_batch(self, input_file: str, output_file: str, batch_size: int = 1000):
        """批量处理文件"""
        print("=" * 60)
        print(f"🚀 Starting Batch Processing")
        print("=" * 60)
        print(f"Input:  {input_file}")
        print(f"Output: {output_file}")
        print(f"Batch size: {batch_size}")
        print()

        input_path = Path(input_file)
        output_path = Path(output_file)

        if not input_path.exists():
            print(f"❌ Error: Input file not found: {input_path}")
            sys.exit(1)

        # 打开文件
        with open(input_path, 'r', encoding='utf-8') as fin, \
             open(output_path, 'w', newline='', encoding='utf-8') as fout:

            # 确定输入格式
            first_line = fin.readline().strip()
            fin.seek(0)

            # 判断是否是CSV文件
            if ',' in first_line or '\t' in first_line:
                reader = csv.reader(fin)
                ips = []
                for row in reader:
                    if row:
                        # 假设第一列是IP
                        ips.append(row[0])
            else:
                # 纯IP列表文件
                ips = [line.strip() for line in fin if line.strip()]

            print(f"Total IPs to query: {len(ips):,}")
            print()

            # CSV writer
            writer = csv.writer(fout)
            writer.writerow([
                'ip', 'country', 'region', 'city',
                'asn', 'organization', 'isp',
                'cloud_provider', 'confidence'
            ])

            # 分批处理
            batch = []
            progress_interval = max(1, len(ips) // 100)

            for i, ip in enumerate(ips, 1):
                batch.append(ip)

                # 达到批量大小时处理
                if len(batch) >= batch_size or i == len(ips):
                    results = self._process_chunk(batch)

                    for result in results:
                        writer.writerow([
                            result['ip'],
                            result['country'],
                            result['region'],
                            result['city'],
                            result['asn'],
                            result['organization'],
                            result['isp'],
                            result['cloud_provider'],
                            result['confidence']
                        ])

                    batch = []

                # 显示进度
                if i % progress_interval == 0 or i == len(ips):
                    self._print_progress(i, len(ips))

        print()
        print("=" * 60)
        print("✅ Batch processing completed!")
        print("=" * 60)
        self._print_stats()

    def _process_chunk(self, ips):
        """处理一批IP"""
        results = []
        for ip in ips:
            result = self.query_single(ip)
            if result['success']:
                self.stats['success'] += 1
            results.append(result)
        return results

    def _print_progress(self, current, total):
        """打印进度"""
        elapsed = time.time() - self.start_time
        progress = current / total * 100
        speed = current / elapsed if elapsed > 0 else 0

        sys.stdout.write(
            f"\rProgress: {current:>8,} / {total:,} "
            f"({progress:>5.1f}%) | "
            f"Speed: {speed:>6.1f} IPs/sec | "
            f"Elapsed: {elapsed:.1f}s"
        )
        sys.stdout.flush()

    def _print_stats(self):
        """打印统计信息"""
        elapsed = time.time() - self.start_time
        total = self.stats['total'] or 1

        print("\n📊 Statistics:")
        print(f"  Total IPs:    {self.stats['total']:,}")
        print(f"  Successful:   {self.stats['success']:,}")
        print(f"  Failed:       {self.stats['failed']:,}")
        print(f"  Cloud IPs:    {self.stats['cloud_ips']:,}")
        print(f"  Success rate: {self.stats['success']/total:.1%}")
        print(f"  Time elapsed: {elapsed:.1f}s")
        if elapsed > 0:
            print(f"  Average speed: {self.stats['total']/elapsed:.1f} IPs/sec")
        print()


def create_sample_input(num_ips=1000, output='sample_ips.txt'):
    """创建测试输入文件"""
    print("Creating sample input file...")

    sample_ips = [
        "8.8.8.8", "1.1.1.1", "9.9.9.9",
        "114.114.114.114", "119.29.29.29",
        "47.95.47.95", "223.5.5.5",
        "180.76.76.76", "208.67.222.222"
    ]

    with open(output, 'w') as f:
        for i in range(num_ips):
            ip = sample_ips[i % len(sample_ips)]
            # 修改最后一位生成变体
            parts = ip.split('.')
            parts[-1] = str((int(parts[-1]) + i) % 255)
            f.write('.'.join(parts) + '\n')

    print(f"✓ Sample file created: {output} ({num_ips} IPs)")


def main():
    parser = argparse.ArgumentParser(
        description='High-performance IP address batch query tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python batch_query.py -i ips.txt -o results.csv

  # With custom batch size
  python batch_query.py -i ips.txt -o results.csv -b 5000

  # Create sample input and process
  python batch_query.py --create-sample 10000 -o results.csv
        """
    )

    parser.add_argument(
        '-i', '--input',
        help='Input file containing IP addresses (one per line or CSV)'
    )

    parser.add_argument(
        '-o', '--output',
        default='ip_results.csv',
        help='Output CSV file (default: ip_results.csv)'
    )

    parser.add_argument(
        '-b', '--batch-size',
        type=int,
        default=10000,
        help='Batch size for processing (default: 10000)'
    )

    parser.add_argument(
        '--create-sample',
        type=int,
        metavar='N',
        help='Create a sample input file with N IPs'
    )

    args = parser.parse_args()

    # 创建示例文件
    if args.create_sample:
        sample_file = 'sample_ips.txt'
        create_sample_input(args.create_sample, sample_file)
        args.input = sample_file

    # 检查输入文件
    if not args.input:
        print("❌ Error: No input file specified")
        print("\nUse --create-sample N to create a sample input file")
        print("Or use -i <input_file> to specify input file")
        sys.exit(1)

    # 创建处理器并运行
    processor = BatchProcessor()
    processor.load_database()
    processor.process_batch(args.input, args.output, args.batch_size)


if __name__ == '__main__':
    main()
