"""
数据模型定义
使用Pydantic模型定义API请求和响应格式
"""
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class LocationResponse(BaseModel):
    """地理位置响应模型"""
    country: Optional[str] = Field(None, description="国家代码 (ISO 3166-1 alpha-2)")
    region: Optional[str] = Field(None, description="省份/州")
    city: Optional[str] = Field(None, description="城市")
    postal_code: Optional[str] = Field(None, description="邮政编码")
    latitude: Optional[float] = Field(None, description="纬度")
    longitude: Optional[float] = Field(None, description="经度")
    timezone: Optional[str] = Field(None, description="时区")

    class Config:
        schema_extra = {
            "example": {
                "country": "US",
                "region": "California",
                "city": "Mountain View",
                "postal_code": "94043",
                "latitude": 37.4056,
                "longitude": -122.0775,
                "timezone": "America/Los_Angeles"
            }
        }


class ASNResponse(BaseModel):
    """ASN/运营商响应模型"""
    asn: Optional[int] = Field(None, description="自治系统号 (ASN)")
    organization: Optional[str] = Field(None, description="组织名称")
    isp: Optional[str] = Field(None, description="互联网服务提供商")

    class Config:
        schema_extra = {
            "example": {
                "asn": 15169,
                "organization": "Google LLC",
                "isp": "Google LLC"
            }
        }


class CloudProviderResponse(BaseModel):
    """云服务商响应模型"""
    provider: Optional[str] = Field(None, description="云服务商名称")
    confidence: Optional[float] = Field(None, description="识别置信度 (0-1)")
    method: Optional[str] = Field(None, description="识别方法 (asn_exact/keyword)")
    is_cloud: bool = Field(False, description="是否为云服务商IP")

    class Config:
        schema_extra = {
            "example": {
                "provider": "Google Cloud (GCP)",
                "confidence": 1.0,
                "method": "asn_exact",
                "is_cloud": True
            }
        }


class IPProfileResponse(BaseModel):
    """IP完整画像响应模型"""
    ip: str = Field(..., description="查询的IP地址")
    location: Optional[LocationResponse] = Field(None, description="地理位置信息")
    asn: Optional[ASNResponse] = Field(None, description="ASN/运营商信息")
    cloud_provider: Optional[CloudProviderResponse] = Field(None, description="云服务商信息")
    query_time_ms: float = Field(..., description="查询耗时 (毫秒)")
    timestamp: datetime = Field(default_factory=datetime.now, description="查询时间")

    class Config:
        schema_extra = {
            "example": {
                "ip": "8.8.8.8",
                "location": {
                    "country": "US",
                    "region": "California",
                    "city": "Mountain View",
                    "postal_code": "94043",
                    "latitude": 37.4056,
                    "longitude": -122.0775,
                    "timezone": "America/Los_Angeles"
                },
                "asn": {
                    "asn": 15169,
                    "organization": "Google LLC",
                    "isp": "Google LLC"
                },
                "cloud_provider": {
                    "provider": "Google Cloud (GCP)",
                    "confidence": 1.0,
                    "method": "asn_exact",
                    "is_cloud": True
                },
                "query_time_ms": 0.23,
                "timestamp": "2025-01-20T10:30:00"
            }
        }


class BatchQueryRequest(BaseModel):
    """批量查询请求"""
    ips: list[str] = Field(..., description="IP地址列表，最多100个", max_items=100)

    class Config:
        schema_extra = {
            "example": {
                "ips": ["8.8.8.8", "1.1.1.1", "114.114.114.114"]
            }
        }


class BatchQueryResponse(BaseModel):
    """批量查询响应"""
    results: dict[str, IPProfileResponse]
    total: int = Field(..., description="查询总数")
    query_time_ms: float = Field(..., description="总耗时 (毫秒)")


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    stats: dict[str, int] = Field(..., description="数据库统计信息")
    uptime_seconds: float = Field(..., description="运行时间 (秒)")


class ErrorResponse(BaseModel):
    """错误响应"""
    error: str = Field(..., description="错误信息")
    detail: Optional[str] = Field(None, description="详细错误描述")
