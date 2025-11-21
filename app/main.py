"""
IP 画像查询服务 - FastAPI 主应用
提供REST API接口查询IP地理位置、运营商和云服务商信息
"""
import time
from datetime import datetime
from typing import List

import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse

from app.database import IPDatabase
from app.cloud_detector import cloud_detector
from app.models import (
    IPProfileResponse,
    BatchQueryRequest,
    BatchQueryResponse,
    HealthResponse,
    ErrorResponse
)

# 创建FastAPI应用
app = FastAPI(
    title="IP Profile Service",
    description="基于 ip-location-db 的IP画像查询服务，提供地理位置、运营商和云服务商识别",
    version="1.0.0"
)

# 导入pathlib
from pathlib import Path

# 获取项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "web"

# 挂载静态文件（Web界面）
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
else:
    print(f"⚠ Warning: Web static directory not found at {STATIC_DIR}")

# 创建数据库实例
ipdb = IPDatabase()
app_start_time = time.time()


# 应用启动时加载数据
@app.on_event("startup")
async def startup_event():
    """应用启动时加载IP数据库"""
    print("=" * 60)
    print("🚀 Starting IP Profile Service...")
    print("=" * 60)

    # 加载地理位置数据（城市级别，包含经纬度）
    print("\n📍 Loading location data...")
    ipdb.load_location_data("data/dbip-city-ipv4.csv")

    # 加载ASN数据（使用更准确的 GeoLite2 数据）
    print("\n🏢 Loading ASN data...")
    ipdb.load_asn_data("data/geolite2-asn-ipv4.csv")

    # 打印统计信息
    stats = ipdb.get_stats()
    print("\n" + "=" * 60)
    print("📊 Database Loaded Successfully!")
    print("=" * 60)
    print(f"  Location ranges: {stats['location_ranges']:,}")
    print(f"  Unique locations: {stats['unique_locations']:,}")
    print(f"  ASN ranges: {stats['asn_ranges']:,}")
    print(f"  Unique ASNs: {stats['unique_asns']:,}")
    print("=" * 60)
    print("\n✅ Service is ready!")


def get_db():
    """获取数据库实例"""
    return ipdb


@app.get(
    "/api/v1/ip/{ip}",
    response_model=IPProfileResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse}
    }
)
async def query_ip(ip: str, db: IPDatabase = Depends(get_db)):
    """
    查询单个IP的完整画像信息

    - 地理位置（国家、省份、城市、经纬度）
    - ASN/运营商信息
    - 云服务商识别

    Args:
        ip: IPv4或IPv6地址

    Returns:
        IPProfileResponse: IP完整画像
    """
    start_time = time.time()

    try:
        # 查询基础信息
        result = db.query(ip)

        if not result['location'] and not result['asn']:
            raise HTTPException(status_code=404, detail=f"No data found for IP: {ip}")

        # 识别云服务商
        cloud_info = None
        has_cloud = False
        if result['asn']:
            asn = result['asn'].asn
            org_name = result['asn'].organization

            cloud_result = cloud_detector.detect(asn=asn, org_name=org_name)
            if cloud_result:
                has_cloud = True
                cloud_info = {
                    "provider": cloud_result['name'],
                    "confidence": cloud_result['confidence'],
                    "method": cloud_result['method'],
                    "is_cloud": has_cloud
                }

        # 构建响应
        location_dict = None
        if result['location']:
            location_dict = {
                "country": result['location'].country,
                "region": result['location'].region,
                "city": result['location'].city,
                "postal_code": result['location'].postal_code,
                "latitude": result['location'].latitude,
                "longitude": result['location'].longitude,
                "timezone": result['location'].timezone
            }

        asn_dict = None
        if result['asn']:
            asn_dict = {
                "asn": result['asn'].asn,
                "organization": result['asn'].organization,
                "isp": result['asn'].isp
            }

        query_time_ms = round((time.time() - start_time) * 1000, 2)

        response = {
            "ip": ip,
            "location": location_dict,
            "asn": asn_dict,
            "cloud_provider": cloud_info,
            "query_time_ms": query_time_ms,
            "timestamp": datetime.now()
        }

        return response

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid IP format: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.post(
    "/api/v1/batch",
    response_model=BatchQueryResponse,
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse}
    }
)
async def batch_query(request: BatchQueryRequest, db: IPDatabase = Depends(get_db)):
    """
    批量查询多个IP的画像信息（最多100个）

    Args:
        request: BatchQueryRequest { ips: ["1.1.1.1", "8.8.8.8"] }

    Returns:
        BatchQueryResponse: 批量查询结果
    """
    if len(request.ips) > 100:
        raise HTTPException(status_code=413, detail="Batch size exceeded maximum limit of 100 IPs")

    start_time = time.time()
    results = {}

    for ip in request.ips:
        try:
            result = db.query(ip)

            # 识别云服务商
            cloud_info = None
            has_cloud = False
            if result['asn']:
                asn = result['asn'].asn
                org_name = result['asn'].organization
                cloud_result = cloud_detector.detect(asn=asn, org_name=org_name)
                if cloud_result:
                    has_cloud = True
                    cloud_info = {
                        "provider": cloud_result['name'],
                        "confidence": cloud_result['confidence'],
                        "method": cloud_result['method'],
                        "is_cloud": has_cloud
                    }

            # 构建location字典
            location_dict = None
            if result['location']:
                location_dict = {
                    "country": result['location'].country,
                    "region": result['location'].region,
                    "city": result['location'].city,
                    "postal_code": result['location'].postal_code,
                    "latitude": result['location'].latitude,
                    "longitude": result['location'].longitude,
                    "timezone": result['location'].timezone
                }

            asn_dict = None
            if result['asn']:
                asn_dict = {
                    "asn": result['asn'].asn,
                    "organization": result['asn'].organization,
                    "isp": result['asn'].isp
                }

            profile = {
                "ip": ip,
                "location": location_dict,
                "asn": asn_dict,
                "cloud_provider": cloud_info,
                "query_time_ms": 0,
                "timestamp": datetime.now()
            }

            results[ip] = profile

        except Exception as e:
            results[ip] = {
                "ip": ip,
                "location": None,
                "asn": None,
                "cloud_provider": None,
                "error": str(e),
                "query_time_ms": 0,
                "timestamp": datetime.now()
            }

    query_time_ms = round((time.time() - start_time) * 1000, 2)

    return {
        "results": results,
        "total": len(results),
        "query_time_ms": query_time_ms
    }


@app.get(
    "/health",
    response_model=HealthResponse
)
async def health_check(db: IPDatabase = Depends(get_db)):
    """
    健康检查接口

    Returns:
        HealthResponse: 服务状态信息
    """
    uptime = time.time() - app_start_time
    stats = db.get_stats()

    return {
        "status": "healthy",
        "stats": stats,
        "uptime_seconds": round(uptime, 2)
    }


@app.get(
    "/admin/reload",
    include_in_schema=False
)
async def reload_database():
    """
    重新加载数据库（手动触发）
    需要验证：生产环境建议添加API Key验证
    """
    try:
        print("\n🔄 Reloading database...")
        ipdb.load_location_data("data/dbip-city-ipv4.csv")
        ipdb.load_asn_data("data/geolite2-asn-ipv4.csv")

        stats = ipdb.get_stats()
        return {
            "status": "success",
            "message": "Database reloaded",
            "stats": stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reload failed: {str(e)}")


@app.get("/api/v1/cloud-providers")
async def list_cloud_providers():
    """
    获取支持的云服务商列表

    Returns:
        {
            "global": [...],
            "china": [...]
        }
    """
    return cloud_detector.get_provider_list()


@app.get("/", response_class=HTMLResponse)
async def root():
    """
    主页 - 重定向到Web界面
    """
    # 重定向到静态HTML
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta http-equiv="refresh" content="0; url=/static/index.html" />
        <title>IP Profile Service</title>
    </head>
    <body>
        <p>Loading IP Profile Web Interface...</p>
        <p>If you are not redirected automatically, please <a href="/static/index.html">click here</a>.</p>
    </body>
    </html>
    """


@app.get("/web", response_class=HTMLResponse)
async def web_ui():
    """
    Web界面入口
    """
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <meta http-equiv="refresh" content="0; url=/static/index.html" />
        <title>IP Profile Service - Web UI</title>
    </head>
    <body>
        <p>Redirecting to Web Interface...</p>
        <p><a href="/static/index.html">Click here if not redirected</a></p>
    </body>
    </html>
    """


if __name__ == "__main__":
    """直接运行"""
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8080,
        reload=True,
        log_level="info"
    )
