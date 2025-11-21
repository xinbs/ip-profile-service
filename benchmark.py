#!/usr/bin/env python3
"""
性能基准测试脚本
测试在不同场景下的查询性能
"""
import sys
import time
import random
import statistics
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.database import IPDatabase


class Benchmark:
    """性能测试类"""

    def __init__(self):
        self.db = IPDatabase()
        self.results = {}

    def load_data(self):
        """加载数据库"""
        print("加载数据库...")
        self.db.load_location_data("data/dbip-country-ipv4.csv")
        self.db.load_asn_data("data/asn-ipv4.csv")
        stats = self.db.get_stats()
        print(f"✓ 加载完成: {stats['location_ranges']:,} 条位置记录")
        print(f"✓ 加载完成: {stats['asn_ranges']:,} 条ASN记录")
        print()

    def generate_test_ips(self, count=10000):
        """生成测试IP"""
        print(f"生成 {count} 个测试IP...")

        # 使用一些已知的IP段
        known_ranges = [
            ("1.0.0.0", "1.255.255.255"),      # APNIC
            ("8.0.0.0", "8.255.255.255"),      # Google
            ("47.0.0.0", "47.255.255.255"),    # Alibaba
            ("114.0.0.0", "114.255.255.255"),  # China Telecom
            ("119.0.0.0", "119.255.255.255"),  # Tencent
            ("180.0.0.0", "180.255.255.255"),  # Baidu
            ("192.0.0.0", "192.255.255.255"),  # Various
            ("223.0.0.0", "223.255.255.255"),  # Alibaba DNS
        ]

        ips = []
        for _ in range(count):
            # 随机选择一个IP段
            start, end = random.choice(known_ranges)
            start_int = self.db.ip_to_int(start)
            end_int = self.db.ip_to_int(end)

            # 生成该段内的随机IP
            ip_int = random.randint(start_int, end_int)

            # 转换回IP字符串
            ip = self._int_to_ip(ip_int)
            ips.append(ip)

        return ips

    @staticmethod
    def _int_to_ip(ip_int):
        """整数转IP"""
        return f"{(ip_int >> 24) & 255}.{(ip_int >> 16) & 255}.{(ip_int >> 8) & 255}.{ip_int & 255}"

    def benchmark_single_query(self, iterations=10000):
        """测试单IP查询性能"""
        print("=" * 60)
        print("📊 测试1: 单IP查询性能")
        print("=" * 60)

        test_ips = self.generate_test_ips(1000)
        results = []

        print(f"执行 {iterations} 次查询...")
        for i in range(iterations):
            ip = random.choice(test_ips)

            start = time.perf_counter()
            result = self.db.query(ip)
            end = time.perf_counter()

            results.append((end - start) * 1000)  # ms

            if (i + 1) % (iterations // 10) == 0:
                progress = (i + 1) / iterations * 100
                print(f"  进度: {progress:.0f}% ({i+1}/{iterations})")

        # 统计分析
        avg_time = statistics.mean(results)
        median_time = statistics.median(results)
        p95 = statistics.quantiles(results, n=20)[18]  # 95th percentile
        p99 = statistics.quantiles(results, n=100)[98]  # 99th percentile
        min_time = min(results)
        max_time = max(results)

        print()
        print("结果:")
        print(f"  平均查询时间: {avg_time:.3f} ms")
        print(f"  中位数: {median_time:.3f} ms")
        print(f"  最小值: {min_time:.3f} ms")
        print(f"  最大值: {max_time:.3f} ms")
        print(f"  95分位: {p95:.3f} ms")
        print(f"  99分位: {p99:.3f} ms")
        print(f"  预估QPS: {1000 / avg_time:.0f}")
        print()

        self.results['single_query'] = {
            'avg_ms': avg_time,
            'median_ms': median_time,
            'min_ms': min_time,
            'max_ms': max_time,
            'p95_ms': p95,
            'p99_ms': p99,
            'estimated_qps': 1000 / avg_time
        }

    def benchmark_bulk_query(self, sizes=[100, 1000, 10000, 100000]):
        """测试批量查询性能"""
        print("=" * 60)
        print("📊 测试2: 批量查询性能")
        print("=" * 60)

        for size in sizes:
            print(f"\n测试批量大小: {size:,} IPs")

            test_ips = self.generate_test_ips(size)

            start = time.perf_counter()
            results = []

            for ip in test_ips:
                result = self.db.query(ip)
                results.append(result)

            end = time.perf_counter()

            elapsed = end - start
            avg_per_ip = elapsed / size * 1000  # ms
            qps = size / elapsed

            print(f"  总耗时: {elapsed:.2f} s")
            print(f"  平均每个IP: {avg_per_ip:.3f} ms")
            print(f"  批量QPS: {qps:.0f}")
            print(f"  吞吐量: {size / elapsed / 1000:.1f} K IPs/s")

            self.results[f'bulk_{size}'] = {
                'size': size,
                'elapsed_s': elapsed,
                'avg_per_ip_ms': avg_per_ip,
                'qps': qps
            }

    def benchmark_concurrent_query(self, num_threads=8, queries_per_thread=1000):
        """测试并发查询性能"""
        print("=" * 60)
        print(f"📊 测试3: 并发查询性能 ({num_threads}线程)")
        print("=" * 60)

        test_ips = self.generate_test_ips(1000)

        import threading
        import queue

        results_queue = queue.Queue()
        threads = []

        def worker():
            """工作线程"""
            thread_results = []
            for _ in range(queries_per_thread):
                ip = random.choice(test_ips)
                start = time.perf_counter()
                self.db.query(ip)
                end = time.perf_counter()
                thread_results.append((end - start) * 1000)
            results_queue.put(thread_results)

        print(f"启动 {num_threads} 个线程，每个线程 {queries_per_thread} 次查询...")
        start = time.perf_counter()

        # 启动线程
        for _ in range(num_threads):
            t = threading.Thread(target=worker)
            t.start()
            threads.append(t)

        # 等待完成
        for t in threads:
            t.join()

        end = time.perf_counter()

        # 收集结果
        all_results = []
        while not results_queue.empty():
            all_results.extend(results_queue.get())

        total_queries = num_threads * queries_per_thread
        elapsed = end - start
        avg_time = statistics.mean(all_results)
        qps = total_queries / elapsed

        print()
        print("结果:")
        print(f"  总查询数: {total_queries:,}")
        print(f"  总耗时: {elapsed:.2f} s")
        print(f"  平均查询时间: {avg_time:.3f} ms")
        print(f"  并发QPS: {qps:.0f}")
        print(f"  平均每个线程QPS: {qps / num_threads:.0f}")
        print()

        self.results['concurrent'] = {
            'threads': num_threads,
            'queries_per_thread': queries_per_thread,
            'total_queries': total_queries,
            'elapsed_s': elapsed,
            'avg_ms': avg_time,
            'qps': qps
        }

    def benchmark_memory_usage(self):
        """测试内存使用"""
        print("=" * 60)
        print("📊 测试4: 内存使用情况")
        print("=" * 60)

        import psutil
        import os

        process = psutil.Process(os.getpid())

        # 测量基础内存
        base_memory = process.memory_info().rss / 1024 / 1024  # MB
        print(f"基础内存使用: {base_memory:.1f} MB")

        # 加载数据库后的内存
        db_memory = process.memory_info().rss / 1024 / 1024
        print(f"加载数据库后: {db_memory:.1f} MB")
        print(f"数据库占用内存: {(db_memory - base_memory):.1f} MB")

        stats = self.db.get_stats()
        if stats['location_ranges'] > 0:
            per_record = (db_memory - base_memory) * 1024 / stats['location_ranges']
            print(f"每条记录平均: {per_record:.2f} KB")

        print()

        self.results['memory'] = {
            'base_mb': base_memory,
            'db_mb': db_memory,
            'db_overhead_mb': db_memory - base_memory
        }

    def benchmark_large_file(self, num_ips=1000000):
        """测试处理大文件"""
        print("=" * 60)
        print(f"📊 测试5: 处理大文件 ({num_ips:,} IPs)")
        print("=" * 60)

        print("生成临时测试文件...")
        test_ips = self.generate_test_ips(num_ips)

        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            temp_file = f.name
            for ip in test_ips:
                f.write(ip + '\n')

        print(f"测试文件: {temp_file}")
        print()

        print("开始处理...")
        processed = 0
        start = time.perf_counter()

        with open(temp_file, 'r') as fin:
            for line in fin:
                ip = line.strip()
                result = self.db.query(ip)
                processed += 1

                if processed % 50000 == 0:
                    elapsed = time.perf_counter() - start
                    speed = processed / elapsed
                    print(f"  已处理: {processed:,} IPs | "
                          f"速度: {speed:.0f} IPs/s | "
                          f"进度: {processed/num_ips:.1%}")

        end = time.perf_counter()
        elapsed = end - start

        print()
        print("结果:")
        print(f"  总IP数: {processed:,}")
        print(f"  总耗时: {elapsed:.2f} s")
        print(f"  平均速度: {processed / elapsed:.0f} IPs/s")
        print(f"  预计100万IP耗时: {1000000 / (processed / elapsed) / 60:.1f} 分钟")
        print()

        import os
        os.unlink(temp_file)

        self.results['large_file'] = {
            'num_ips': num_ips,
            'elapsed_s': elapsed,
            'ips_per_second': processed / elapsed
        }

    def run_full_benchmark(self):
        """运行完整测试"""
        print()
        print("╔" + "=" * 58 + "╗")
        print("║" + " " * 12 + "IP Profile Service Benchmark" + " " * 15 + "║")
        print("╚" + "=" * 58 + "╝")
        print()

        self.load_data()

        # 运行各项测试
        self.benchmark_single_query()
        self.benchmark_bulk_query()
        self.benchmark_concurrent_query()
        self.benchmark_memory_usage()
        self.benchmark_large_file()

        # 打印总结
        self.print_summary()

    def print_summary(self):
        """打印测试总结"""
        print()
        print("╔" + "=" * 58 + "╗")
        print("║" + " " * 20 + "测试总结" + " " * 28 + "║")
        print("╚" + "=" * 58 + "╝")
        print()

        # 单查询性能
        if 'single_query' in self.results:
            r = self.results['single_query']
            print("📈 查询性能:")
            print(f"  平均延迟: {r['avg_ms']:.3f} ms")
            print(f"  预估QPS: {r['estimated_qps']:.0f}")
            print()

        # 内存使用
        if 'memory' in self.results:
            r = self.results['memory']
            print("💾 内存使用:")
            print(f"  数据库占用: {r['db_overhead_mb']:.1f} MB")
            print()

        # 批量性能
        if 'bulk_100000' in self.results:
            r = self.results['bulk_100000']
            print("🚀 批量处理:")
            print(f"  100K IPs 耗时: {r['elapsed_s']:.1f} s")
            print(f"  吞吐量: {r['ips_per_second']/1000:.1f} K IPs/s")
            print()

        # 大文件处理
        if 'large_file' in self.results:
            r = self.results['large_file']
            print("📁 大文件处理:")
            minutes = 1000000 / r['ips_per_second'] / 60
            print(f"  处理100万IP预计: {minutes:.1f} 分钟")
            print()

        # 并发性能
        if 'concurrent' in self.results:
            r = self.results['concurrent']
            print("⚡ 并发性能:")
            print(f"  {r['threads']}线程QPS: {r['qps']:.0f}")
            print()

        # 性能评分
        score = self._calculate_score()
        print("🏆 性能评分:")
        print(f"  {score}/100")
        print()

        print("=" * 60)

    def _calculate_score(self):
        """计算性能评分"""
        score = 0

        if 'single_query' in self.results:
            qps = self.results['single_query']['estimated_qps']
            if qps > 5000:
                score += 30
            elif qps > 3000:
                score += 20
            elif qps > 1000:
                score += 10

        if 'concurrent' in self.results:
            qps = self.results['concurrent']['qps']
            if qps > 10000:
                score += 30
            elif qps > 5000:
                score += 20
            elif qps > 2000:
                score += 10

        if 'large_file' in self.results:
            speed = self.results['large_file']['ips_per_second']
            if speed > 100000:
                score += 20
            elif speed > 50000:
                score += 15
            elif speed > 20000:
                score += 10

        if 'memory' in self.results:
            memory = self.results['memory']['db_overhead_mb']
            if memory < 1000:
                score += 20
            elif memory < 2000:
                score += 15
            elif memory < 4000:
                score += 10

        return min(100, score)


if __name__ == '__main__':
    bench = Benchmark()
    bench.run_full_benchmark()
