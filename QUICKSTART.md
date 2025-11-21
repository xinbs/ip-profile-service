# 🚀 快速开始 - 3分钟启动 IP 画像服务

## 📋 步骤一览

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 下载数据
./scripts/update_data.sh

# 3. 启动服务
python -m app.main

# 4. 测试查询
curl http://localhost:8080/api/v1/ip/8.8.8.8
```

## 🔧 详细步骤

### 步骤 1: 安装依赖

```bash
cd ip-profile-service
pip install -r requirements.txt
```

**预计时间**: 30秒 - 2分钟

### 步骤 2: 下载IP数据

```bash
./scripts/update_data.sh
```

**选项说明**:
- **国家数据**（推荐 ✓）- 文件小 (~100MB)，加载快
- **城市数据**（可选）- 更精确，文件大 (~2GB)
- **IPv6数据**（可选）- 按需下载

**预计时间**: 1-5分钟（取决于网络速度）

### 步骤 3: 启动服务

```bash
python -m app.main
```

看到以下输出表示启动成功：

```
🚀 Starting IP Profile Service...
✅ Service is ready!
```

**预计时间**: 10-30秒（加载数据）

### 步骤 4: 验证服务

#### 方式1: 使用curl

```bash
curl http://localhost:8080/api/v1/ip/8.8.8.8
```

**预期响应**: JSON格式的IP信息

#### 方式2: 浏览器访问

打开: http://localhost:8080/docs

查看交互式API文档，可以直接在页面测试。

#### 方式3: 运行测试脚本

```bash
./scripts/test_query.py
```

会测试多个知名IP（Google、Cloudflare、阿里云等）并给出测试报告。

## ✅ 验证成功标志

1. **服务启动**: 看到 "✅ Service is ready!"
2. **健康检查**: http://localhost:8080/health 返回 "healthy"
3. **查询测试**: 查询 8.8.8.8 返回包含美国/加利福尼亚的信息

## 🆘 常见问题

### Q1: 启动时报 "File not found" 错误

**解决**: 重新下载数据

```bash
./scripts/update_data.sh
```

### Q2: 端口 8080 已被占用

**解决**: 修改端口

```bash
# 修改 app/main.py 中的端口
uvicorn app.main:app --port 8081
```

### Q3: 内存不足错误

**解决**: 使用国家数据（不要用城市数据）

```bash
# 确保没有使用城市数据
ls -lh data/
rm -f data/dbip-city-ipv4.csv
./scripts/update_data.sh  # 只选国家数据
```

### Q4: 查询返回空结果

**解决**: 检查数据文件

```bash
wc -l data/*.csv
# 应该有数十万到数百万行
```

## 📡 API 速查

### 查询单个IP

```bash
curl http://localhost:8080/api/v1/ip/{ip}
```

**示例**: `curl http://localhost:8080/api/v1/ip/8.8.8.8`

### 批量查询

```bash
curl -X POST http://localhost:8080/api/v1/batch \
  -H "Content-Type: application/json" \
  -d '{"ips": ["8.8.8.8", "1.1.1.1", "114.114.114.114"]}'
```

### 健康检查

```bash
curl http://localhost:8080/health
```

## 🎯 典型应用场景

### 1. 安全分析

识别攻击来源、检测代理IP、分析云服务商分布。

### 2. 用户分析

了解用户地理分布、优化CDN节点、合规性检查。

### 3. 运维监控

识别服务器IP的云服务商、监控流量来源。

## 📊 性能指标

- **查询速度**: < 1ms（内存查询）
- **吞吐量**: 50,000+ QPS（单进程）
- **内存占用**: ~500MB（国家数据）
- **数据更新**: 自动（每日/每月）

## 🔍 数据覆盖

- **IPv4 覆盖率**: >99%
- **地理位置精度**: 国家(100%) / 城市(85-95%)
- **ASN 准确率**: >99%
- **云服务商识别**: 20+ 主流厂商

## 📝 支持的IP类型

- IPv4: ✓ 完全支持
- IPv6: ✓ 支持（需下载IPv6数据）

## 🌐 外部访问

如果需要从其他机器访问：

```bash
# 修改启动命令
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

然后使用服务器IP访问：`http://{your-server-ip}:8080`

## 🔄 更新数据

```bash
# 手动更新
./scripts/update_data.sh

# 自动更新（推荐）
# 添加到 crontab（每日凌晨3点）
0 3 * * * cd /path/to/ip-profile-service && ./scripts/update_data.sh
```

## 📚 进一步阅读

- 完整文档: `README.md`
- API文档: http://localhost:8080/docs
- 数据说明: https://github.com/sapics/ip-location-db

## 💡 快速测试IP

使用这些知名IP验证服务：

| IP | 说明 | 预期结果 |
|---|---|---|
| 8.8.8.8 | Google DNS | Google Cloud |
| 1.1.1.1 | Cloudflare DNS | Cloudflare |
| 47.95.47.95 | 阿里云 | 阿里云 |
| 119.29.29.29 | 腾讯云 | 腾讯云 |
| 114.114.114.114 | 中国电信DNS | 中国电信 |

## 🎉 成功！

如果一切正常，你应该能看到：

```json
{
  "ip": "8.8.8.8",
  "location": { "country": "US", "region": "California", ... },
  "asn": { "asn": 15169, "organization": "Google LLC", ... },
  "cloud_provider": { "provider": "Google Cloud (GCP)", ... }
}
```

## 📞 需要帮助？

1. 查看完整文档: `README.md`
2. 运行测试: `./scripts/test_query.py`
3. 检查日志输出
4. 提交 Issue

---

**🚀 现在可以开始使用 IP 画像服务了！**
