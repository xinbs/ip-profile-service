"""
IP 数据库核心模块
负责数据加载、IP查询、二分查找算法
"""
import socket
import csv
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import ipaddress


@dataclass
class LocationInfo:
    """地理位置信息"""
    country: str
    region: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None


@dataclass
class ASNInfo:
    """ASN/运营商信息"""
    asn: int
    organization: str
    isp: Optional[str] = None


@dataclass
class IPRange:
    """IP范围数据"""
    start: int
    end: int
    info_index: int


class IPDatabase:
    """IP数据库主类"""

    def __init__(self):
        self.location_ranges: List[IPRange] = []
        self.locations: List[LocationInfo] = []
        self.asn_ranges: List[IPRange] = []
        self.asn_info: List[ASNInfo] = []

    @staticmethod
    def ip_to_int(ip: str) -> int:
        """
        IP地址转换为整数
        IPv4: 32位整数
        IPv6: 128位整数
        """
        try:
            if '.' in ip:  # IPv4
                return int.from_bytes(socket.inet_aton(ip), 'big')
            elif ':' in ip:  # IPv6
                return int.from_bytes(socket.inet_pton(socket.AF_INET6, ip), 'big')
            else:
                raise ValueError(f"Invalid IP format: {ip}")
        except Exception as e:
            raise ValueError(f"Failed to parse IP {ip}: {e}")

    @staticmethod
    def _parse_csv_row(row: List[str]) -> List[str]:
        """解析CSV行，处理引号问题"""
        return [field.strip('"') for field in row]

    def load_location_data(self, filepath: str) -> None:
        """
        加载地理位置数据（CSV格式）

        CSV格式示例：
        ip_start,ip_end,country_code,province,city,postal_code,latitude,longitude,timezone
        1.0.0.0,1.0.0.255,US,California,San Jose,95141,37.3388,-121.8914,America/Los_Angeles
        """
        print(f"Loading location data from {filepath}...")

        self.location_ranges = []
        self.locations = []

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)

                # 跳过可能的标题行（根据内容判断）
                first_row = next(reader)
                if not first_row[0].replace('.', '').replace(':', '').isdigit():
                    # 是标题行，继续
                    pass
                else:
                    # 不是标题行，处理这一行
                    f.seek(0)

                row_count = 0
                for row in reader:
                    if not row or len(row) < 3:
                        continue

                    try:
                        # 解析字段
                        row = self._parse_csv_row(row)
                        start_ip = row[0]
                        end_ip = row[1]
                        country = row[2]

                        # 转换IP为整数
                        start_int = self.ip_to_int(start_ip)
                        end_int = self.ip_to_int(end_ip)

                        # 提取其他字段（如果存在）
                        # dbip-city format: start, end, country, region, district, city, zipcode, lat, lng, timezone_offset
                        region = row[3] if len(row) > 3 else None
                        # row[4] is district (often empty)
                        city = row[5] if len(row) > 5 else None
                        postal_code = row[6] if len(row) > 6 else None
                        latitude = float(row[7]) if len(row) > 7 and row[7] else None
                        longitude = float(row[8]) if len(row) > 8 and row[8] else None
                        timezone = row[9] if len(row) > 9 else None

                        # 存储位置信息
                        location = LocationInfo(
                            country=country,
                            region=region,
                            city=city,
                            postal_code=postal_code,
                            latitude=latitude,
                            longitude=longitude,
                            timezone=timezone
                        )
                        info_idx = len(self.locations)
                        self.locations.append(location)

                        # 存储范围数据
                        self.location_ranges.append(IPRange(
                            start=start_int,
                            end=end_int,
                            info_index=info_idx
                        ))

                        row_count += 1
                        if row_count % 100000 == 0:
                            print(f"  Loaded {row_count} location records...")

                    except Exception as e:
                        # 行解析失败，跳过
                        continue

            print(f"✓ Loaded {len(self.location_ranges)} location ranges, {len(self.locations)} unique locations")

        except FileNotFoundError:
            print(f"✗ Location data file not found: {filepath}")

    def load_asn_data(self, filepath: str) -> None:
        """
        加载ASN数据（CSV格式）

        CSV格式示例：
        ip_start,ip_end,asn,organization
        1.0.0.0,1.0.0.255,13335,APNIC-LABS
        """
        print(f"Loading ASN data from {filepath}...")

        self.asn_ranges = []
        self.asn_info = []

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)

                # 跳过标题行（如果有）
                first_row = next(reader)
                if not first_row[0].replace('.', '').replace(':', '').isdigit():
                    pass
                else:
                    f.seek(0)

                row_count = 0
                for row in reader:
                    if not row or len(row) < 4:
                        continue

                    try:
                        row = self._parse_csv_row(row)
                        start_ip = row[0]
                        end_ip = row[1]
                        asn = int(row[2])
                        organization = row[3]

                        start_int = self.ip_to_int(start_ip)
                        end_int = self.ip_to_int(end_ip)

                        asn_data = ASNInfo(
                            asn=asn,
                            organization=organization,
                            isp=organization
                        )
                        info_idx = len(self.asn_info)
                        self.asn_info.append(asn_data)

                        self.asn_ranges.append(IPRange(
                            start=start_int,
                            end=end_int,
                            info_index=info_idx
                        ))

                        row_count += 1
                        if row_count % 50000 == 0:
                            print(f"  Loaded {row_count} ASN records...")

                    except Exception as e:
                        continue

            print(f"✓ Loaded {len(self.asn_ranges)} ASN ranges, {len(self.asn_info)} unique ASNs")

        except FileNotFoundError:
            print(f"✗ ASN data file not found: {filepath}")

    def find_location(self, ip: str) -> Optional[LocationInfo]:
        """查询IP对应的地理位置"""
        try:
            ip_int = self.ip_to_int(ip)
            return self._binary_search(ip_int, self.location_ranges, self.locations)
        except ValueError:
            return None

    def find_asn(self, ip: str) -> Optional[ASNInfo]:
        """查询IP对应的ASN信息"""
        try:
            ip_int = self.ip_to_int(ip)
            return self._binary_search(ip_int, self.asn_ranges, self.asn_info)
        except ValueError:
            return None

    @staticmethod
    def _binary_search(ip_int: int, ranges: List[IPRange], info_list: list) -> Optional:
        """
        二分查找IP所在的范围

        参数:
            ip_int: IP整数形式
            ranges: IP范围列表（必须按start排序）
            info_list: 对应的信息列表

        返回:
            找到的信息对象，或None
        """
        if not ranges:
            return None

        left, right = 0, len(ranges) - 1

        while left <= right:
            mid = (left + right) // 2
            ip_range = ranges[mid]

            if ip_range.start <= ip_int <= ip_range.end:
                return info_list[ip_range.info_index]
            elif ip_int < ip_range.start:
                right = mid - 1
            else:
                left = mid + 1

        return None

    def query(self, ip: str) -> Dict:
        """
        查询IP的完整画像信息

        返回:
            {
                'ip': str,
                'location': LocationInfo or None,
                'asn': ASNInfo or None
            }
        """
        if not ip:
            return {'ip': None, 'location': None, 'asn': None}

        return {
            'ip': ip,
            'location': self.find_location(ip),
            'asn': self.find_asn(ip)
        }

    def get_stats(self) -> Dict[str, int]:
        """获取数据库统计信息"""
        return {
            'location_ranges': len(self.location_ranges),
            'unique_locations': len(self.locations),
            'asn_ranges': len(self.asn_ranges),
            'unique_asns': len(self.asn_info)
        }
