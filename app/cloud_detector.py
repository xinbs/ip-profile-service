"""
云服务商识别模块
通过ASN号或组织名称识别主流云服务商
"""
from typing import Optional, Dict, Any


class CloudDetector:
    """云服务商检测器"""

    def __init__(self):
        # ASN精确匹配表（主流云服务商的ASN号）
        self.cloud_asn_db = {
            # Amazon AWS
            '16509': {'name': 'Amazon AWS', 'confidence': 1.0},
            '14618': {'name': 'Amazon AWS', 'confidence': 1.0},
            '38895': {'name': 'Amazon AWS', 'confidence': 1.0},
            '7224': {'name': 'Amazon AWS', 'confidence': 1.0},

            # Google Cloud
            '15169': {'name': 'Google Cloud (GCP)', 'confidence': 1.0},
            '19527': {'name': 'Google Cloud (GCP)', 'confidence': 1.0},
            '396982': {'name': 'Google Cloud (GCP)', 'confidence': 1.0},

            # Microsoft Azure
            '8068': {'name': 'Microsoft Azure', 'confidence': 1.0},
            '8075': {'name': 'Microsoft Azure', 'confidence': 1.0},
            '12076': {'name': 'Microsoft Azure', 'confidence': 1.0},

            # 阿里云
            '37963': {'name': 'Alibaba Cloud', 'confidence': 1.0},
            '45102': {'name': 'Alibaba Cloud', 'confidence': 1.0},
            '45096': {'name': 'Alibaba Cloud', 'confidence': 1.0},
            '146966': {'name': 'Alibaba Cloud', 'confidence': 1.0},

            # 腾讯云
            '45090': {'name': 'Tencent Cloud', 'confidence': 1.0},
            '132203': {'name': 'Tencent Cloud', 'confidence': 1.0},
            '132591': {'name': 'Tencent Cloud', 'confidence': 1.0},

            # 华为云
            '136907': {'name': 'Huawei Cloud', 'confidence': 1.0},
            '55960': {'name': 'Huawei Cloud', 'confidence': 1.0},

            # 百度云
            '38365': {'name': 'Baidu Cloud', 'confidence': 1.0},
            '55958': {'name': 'Baidu Cloud', 'confidence': 1.0},

            # 金山云
            '137709': {'name': 'Kingsoft Cloud', 'confidence': 1.0},

            # UCloud
            '135377': {'name': 'UCloud', 'confidence': 1.0},
            '10004': {'name': 'UCloud', 'confidence': 1.0},

            # 青云QingCloud
            '132719': {'name': 'QingCloud', 'confidence': 1.0},

            # 天翼云（中国电信）
            '4134': {'name': 'CTYun (China Telecom)', 'confidence': 0.8},
            '4809': {'name': 'CTYun (China Telecom)', 'confidence': 0.8},

            # 移动云
            '56048': {'name': 'eCloud (China Mobile)', 'confidence': 0.8},

            # 联通云
            '4837': {'name': 'China Unicom Cloud', 'confidence': 0.8},

            # DigitalOcean
            '14061': {'name': 'DigitalOcean', 'confidence': 1.0},

            # Linode (Akamai)
            '63949': {'name': 'Linode (Akamai)', 'confidence': 1.0},

            # Vultr
            '20473': {'name': 'Vultr', 'confidence': 1.0},

            # Cloudflare
            '13335': {'name': 'Cloudflare', 'confidence': 1.0},

            # Oracle Cloud
            '31898': {'name': 'Oracle Cloud', 'confidence': 1.0},
            '714': {'name': 'Oracle Cloud', 'confidence': 1.0},

            # IBM Cloud
            '36351': {'name': 'IBM Cloud', 'confidence': 1.0},
            '16624': {'name': 'IBM Cloud', 'confidence': 1.0},

            # OVH Cloud
            '16276': {'name': 'OVH Cloud', 'confidence': 1.0},
        }

        # 关键词匹配表（用于兜底识别）
        self.cloud_keywords = {
            'aws': 'Amazon AWS',
            'amazon': 'Amazon AWS',
            'aliyun': 'Alibaba Cloud',
            'alibaba': 'Alibaba Cloud',
            'tencent': 'Tencent Cloud',
            'google cloud': 'Google Cloud (GCP)',
            'gcp': 'Google Cloud (GCP)',
            'microsoft azure': 'Microsoft Azure',
            'azure': 'Microsoft Azure',
            'huawei': 'Huawei Cloud',
            'huaweicloud': 'Huawei Cloud',
            'baidu': 'Baidu Cloud',
            'baidu cloud': 'Baidu Cloud',
            'kingsoft': 'Kingsoft Cloud',
            'ucloud': 'UCloud',
            'qingcloud': 'QingCloud',
            'ctyun': 'CTYun',
            'chinamobile': 'China Mobile eCloud',
            'chinamobile cloud': 'China Mobile eCloud',
            'digitalocean': 'DigitalOcean',
            'linode': 'Linode',
            'vultr': 'Vultr',
            'cloudflare': 'Cloudflare',
            'oracle cloud': 'Oracle Cloud',
            'ibm cloud': 'IBM Cloud',
            'ovh': 'OVH Cloud',
            'ovhcloud': 'OVH Cloud',
        }

    def detect_by_asn(self, asn: int) -> Optional[Dict[str, Any]]:
        """
        通过ASN号识别云服务商

        参数:
            asn: ASN号（整数）

        返回:
            {
                'provider': str,
                'confidence': float (0-1)
            } or None
        """
        asn_str = str(asn)
        if asn_str in self.cloud_asn_db:
            return self.cloud_asn_db[asn_str]
        return None

    def detect_by_name(self, org_name: str) -> Optional[Dict[str, Any]]:
        """
        通过组织名称识别云服务商（关键词匹配）

        参数:
            org_name: 组织/ISP名称

        返回:
            {
                'provider': str,
                'confidence': float (0-1)
            } or None
        """
        if not org_name:
            return None

        org_lower = org_name.lower()

        # 精确关键词匹配
        for keyword, provider in self.cloud_keywords.items():
            if keyword in org_lower:
                # 根据匹配质量设置置信度
                if org_lower == keyword or org_lower.startswith(keyword + ' '):
                    confidence = 0.95
                else:
                    confidence = 0.7

                return {
                    'provider': provider,
                    'confidence': confidence
                }

        return None

    def detect(self, asn: int = None, org_name: str = None) -> Optional[Dict[str, Any]]:
        """
        综合识别云服务商

        优先级：
        1. ASN精确匹配（最准确）
        2. 组织名称关键词匹配（兜底）

        参数:
            asn: ASN号
            org_name: 组织名称

        返回:
            {
                'provider': str,
                'confidence': float,
                'method': 'asn_exact' or 'keyword'
            } or None
        """
        # 1. 优先ASN匹配
        if asn is not None:
            result = self.detect_by_asn(asn)
            if result:
                return {
                    **result,
                    'method': 'asn_exact'
                }

        # 2. 关键词兜底匹配
        if org_name:
            result = self.detect_by_name(org_name)
            if result:
                return {
                    **result,
                    'method': 'keyword'
                }

        return None

    def get_provider_list(self) -> Dict[str, list]:
        """获取支持的云服务商列表"""
        providers = {
            'global': [
                'Amazon AWS', 'Google Cloud (GCP)', 'Microsoft Azure',
                'Alibaba Cloud', 'Tencent Cloud', 'Huawei Cloud',
                'DigitalOcean', 'Linode (Akamai)', 'Vultr',
                'Cloudflare', 'Oracle Cloud', 'IBM Cloud', 'OVH Cloud'
            ],
            'china': [
                'Alibaba Cloud', 'Tencent Cloud', 'Huawei Cloud',
                'Baidu Cloud', 'Kingsoft Cloud', 'UCloud',
                'QingCloud', 'CTYun', 'China Mobile eCloud'
            ]
        }
        return providers


# 全局实例
cloud_detector = CloudDetector()
