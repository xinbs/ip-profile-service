# IP Profile Service

基于 [ip-location-db](https://github.com/sapics/ip-location-db) 的轻量级 IP 画像查询服务。

用于查询 IP 地址的地理位置、运营商信息和云服务商识别。

## ✨ 功能特性

- 📍 **地理位置查询**：国家、省份、城市、经纬度、时区
- 🏢 **运营商识别**：ASN号、组织名称、ISP
- ☁️ **云服务商检测**：AWS、阿里云、腾讯云、Google Cloud、Azure 等 20+ 云厂商
- ⚡ **高性能**：内存加载，二分查找优化，查询延迟 < 1ms
- 📡 **多格式支持**：支持 IPv4 和 IPv6
- 🚀 **简单易用**：提供 REST API 和批量查询接口
- 🔄 **自动更新**：容器内置自动更新机制，每日同步最新数据

## � 快速部署

### 使用 Docker Compose (推荐)

只需一条命令即可启动服务，系统会自动完成：
1. 下载最新的 IP 数据库（包含国家、城市和 ASN 数据）
2. 启动 API 服务
3. 开启每日自动更新守护进程

```bash
docker-compose up -d --build
```

服务启动后，访问：

- **Web 界面**：http://localhost:3080
- **API 文档**：http://localhost:3080/docs
- **健康检查**：http://localhost:3080/health

### 环境变量配置

可以在 `docker-compose.yml` 中调整以下环境变量：

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `PORT` | `3080` | 服务端口 |
| `DATA_CHOICE` | `3` | 数据下载选项：`1`=仅国家, `2`=仅城市, `3`=全部(推荐) |
| `DOWNLOAD_IPV6` | `n` | 是否下载 IPv6 数据：`y`/`n` |

## 🔄 自动更新机制

本项目内置了智能的数据更新机制：

1. **首次启动**：容器启动时会自动检测数据文件，如果缺失会自动下载。
2. **每日更新**：后台守护进程 (`auto_update_daemon.sh`) 每 24 小时检查并下载最新数据。
3. **热重载**：数据更新完成后，会自动触发服务重载，无需重启容器。
4. **备份策略**：更新前会自动备份旧数据到 `data/backup` 目录，仅保留最近一次备份。

## 📊 数据说明

默认情况下（`DATA_CHOICE=3`），服务会下载并使用以下数据：

- **城市级数据** (`dbip-city-ipv4.csv`)：包含国家、省份、城市、经纬度等详细信息。
- **ASN 数据** (`geolite2-asn-ipv4.csv`)：包含运营商和云服务商信息。
- **国家级数据** (`dbip-country-ipv4.csv`)：作为备用或轻量级查询使用。

## 📡 API 接口示例

### 1. 查询单个IP

**GET** `/api/v1/ip/{ip}`

```bash
curl http://localhost:3080/api/v1/ip/8.8.8.8
```

**响应：**

```json
{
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
    "is_cloud": true
  }
}
```

### 2. 批量查询

**POST** `/api/v1/batch`

```bash
curl -X POST http://localhost:3080/api/v1/batch \
  -H "Content-Type: application/json" \
  -d '{"ips": ["8.8.8.8", "1.1.1.1"]}'
```

##  项目结构

```
ip-profile-service/
├── app/
│   ├── main.py              # FastAPI 主应用
│   ├── database.py          # 数据库核心逻辑
│   └── cloud_detector.py    # 云服务商识别
├── data/                    # 数据目录（自动生成）
├── scripts/
│   ├── start.sh             # 容器启动脚本
│   ├── auto_update_daemon.sh # 自动更新守护进程
│   └── update_data_fixed.sh # 数据下载核心脚本
├── docker-compose.yml       # 容器编排配置
└── README.md                # 本文档
```

## 📋 许可证

本项目使用 MIT 许可证。数据来源遵循其各自的许可证（DB-IP CC BY 4.0, GeoLite2 CC BY-SA 4.0）。
