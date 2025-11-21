# 📖 使用指南

## 目录

1. [快速开始](#快速开始)
2. [工作原理](#工作原理)
3. [使用方式对比](#使用方式对比)
4. [批量查询大量IP](#批量查询大量IP)
5. [数据再利用](#数据再利用)
6. [性能优化](#性能优化)
7. [常见问题](#常见问题)

---

## 快速开始

### 1. 启动服务

```bash
cd ip-profile-service

# 方式1: 一键启动
./quickstart.sh

# 方式2: 手动启动
./scripts/update_data.sh  # 下载数据
python -m app.main         # 启动服务
```

### 2. 验证服务

```bash
# 测试查询
curl http://localhost:8080/api/v1/ip/8.8.8.8

# 运行测试脚本
./scripts/test_query.py
```

### 3. 批量查询

```bash
# 方式1: API批量
python batch_query.py -i ips.txt -o results.csv

# 方式2: 生成测试数据并查询
python batch_query.py --create-sample 10000 -o results.csv
```

---

## 工作原理

**不是在线查询！数据完全本地化！**

```
┌─────────────────────────────────────────────────────────┐
│  数据流程                                               │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  1. 下载阶段（一次性）⬇                                │
│     CDN/jsDelivr → data/dbip-country-ipv4.csv          │
│                    data/asn-ipv4.csv                    │
│                                                         │
│  2. 加载阶段（启动时）⬇                               │
│     CSV文件 → 内存数据结构（排序数组）                 │
│                                                         │
│  3. 查询阶段（运行时）⬇                                │
│     IP → 二分查找 → 结果（< 1ms）                      │
│     ↑                                                   │
│     └─ 完全本地，无网络请求                            │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**生成的本地文件：**
- `data/dbip-country-ipv4.csv` - 地理位置数据 (~100MB)
- `data/asn-ipv4.csv` - ASN/运营商数据 (~50MB)
- **这些CSV文件就是数据库！可以复用！**

---

## 使用方式对比

| 方式 | 启动命令 | 优点 | 缺点 | 适用场景 |
|-----|---------|------|------|---------|
| **REST API** | `python -m app.main` | HTTP接口，跨语言 | 有HTTP开销 | Web服务/微服务 |
| **Python库** | 直接调用函数 | 最高性能 | 仅限Python | Python项目集成 |
| **批量脚本** | `batch_query.py` | 处理大文件 | 需要Python | 离线批处理 |
| **CSV数据** | 直接使用CSV | 通用格式 | 需要编写查询 | 其他数据库/语言 |

---

## 批量查询大量IP

### 场景1: 处理10万IP内（推荐batch_query.py）

```bash
# 创建IP列表文件
cat > ips.txt << EOF
8.8.8.8
1.1.1.1
114.114.114.114
... # 更多IP
EOF

# 批量查询
python batch_query.py -i ips.txt -o results.csv

# 查看结果
head results.csv
```

**性能：**
- 10万IP：约10-15秒
- 内存占用：~500MB（固定）
- 输出：包含位置、ASN、云服务商的CSV文件

---

### 场景2: 百万级IP（使用parallel_batch.py）

```python
# parallel_batch.py
import multiprocessing as mp
from app.database import IPDatabase

def worker(ip_chunk):
    db = IPDatabase()
    db.load_location_data("data/dbip-country-ipv4.csv")
    db.load_asn_data("data/asn-ipv4.csv")

    results = []
    for ip in ip_chunk:
        result = db.query(ip)
        results.append((ip, result))
    return results

# 分割IP列表并并行处理
with mp.Pool(8) as pool:
    results = pool.map(worker, ip_chunks)
```

**优点：**
- 充分利用多核CPU
- 8核：速度提升5-7倍
- 16核：速度提升10-12倍

---

### 场景3: 千万级IP（使用ClickHouse）

```sql
-- 1. 导入ClickHouse
clickhouse-client --query="INSERT INTO ip_location FORMAT CSV" < data/dbip-country-ipv4.csv

-- 2. 查询
SELECT * FROM ip_location WHERE ip_start <= IPv4StringToNum('8.8.8.8') AND ip_end >= IPv4StringToNum('8.8.8.8');

-- 3. 批量查询
SELECT * FROM ip_location WHERE ip_start <= IPv4StringToNum(ip) AND ip_end >= IPv4StringToNum(ip)
FROM (SELECT '8.8.8.8' as ip UNION ALL SELECT '1.1.1.1');
```

---

## 数据再利用

### 方式1: 在Python中重复使用

数据库只需要加载一次，可以多次查询：

```python
from app.database import IPDatabase

# 1. 加载一次
db = IPDatabase()
db.load_location_data("data/dbip-country-ipv4.csv")
db.load_asn_data("data/asn-ipv4.csv")

# 2. 查询无数次
for ip in large_ip_list:
    result = db.query(ip)
    process(result)
```

---

### 方式2: 作为CSV数据库导入MySQL/PostgreSQL

```sql
-- PostgreSQL
CREATE TABLE ip_location (
    ip_start INET,
    ip_end INET,
    country_code VARCHAR(2),
    region VARCHAR(100),
    city VARCHAR(100),
    latitude NUMERIC(9,6),
    longitude NUMERIC(9,6)
);

-- 导入数据
\copy ip_location FROM 'data/dbip-country-ipv4.csv' CSV

-- 创建索引
CREATE INDEX idx_ip_range ON ip_location USING gist (ip_range);

-- 查询
SELECT * FROM ip_location WHERE ip_range >>= '8.8.8.8'::INET;
```

---

### 方式3: 转换为MMDB格式（跨语言使用）

```bash
# 安装 mmdbctl
go install github.com/maxmind/mmdbctl@latest

# 转换CSV到MMDB
mmdbctl import csv data/dbip-country-ipv4.csv output.mmdb

# 在Go中使用
package main

import (
    "github.com/oschwald/geoip2-golang"
    "net"
)

db, _ := geoip2.Open("output.mmdb")
record, _ := db.Country(net.ParseIP("8.8.8.8"))
fmt.Println(record.Country.IsoCode)  // US
```

---

### 方式4: 其他语言直接使用CSV

**Java示例：**
```java
// 使用开源库如 Apache Commons CSV
CSVParser parser = CSVParser.parse(
    new File("data/dbip-country-ipv4.csv"),
    StandardCharsets.UTF_8,
    CSVFormat.DEFAULT
);

// 加载到内存并排序
List<IPRange> ranges = new ArrayList<>();
for (CSVRecord record : parser) {
    ranges.add(new IPRange(
        ipToInt(record.get(0)),
        ipToInt(record.get(1)),
        record.get(2)  // country
    ));
}
ranges.sort(Comparator.comparingLong(r -> r.start));

// 二分查找
public String findCountry(String ip) {
    int target = ipToInt(ip);
    int left = 0, right = ranges.size() - 1;

    while (left <= right) {
        int mid = (left + right) / 2;
        IPRange range = ranges.get(mid);

        if (target >= range.start && target <= range.end) {
            return range.country;
        } else if (target < range.start) {
            right = mid - 1;
        } else {
            left = mid + 1;
        }
    }
    return null;
}
```

---

## 性能优化

### 1. 内存优化

```python
# 只加载必要字段
db.load_location_data("data/dbip-country-ipv4.csv")  # 只到城市级别

# 或者只加载国家级别（更快，更小）
# db.load_location_data("data/dbip-country-ipv4.csv")
```

| 数据类型 | 加载时间 | 内存占用 | 精度 |
|---------|---------|---------|------|
| 国家数据 | ~5秒 | ~200MB | 国家 |
| 省/州数据 | ~8秒 | ~350MB | 省份 |
| 城市数据 | ~30秒 | ~500MB | 城市 |

---

### 2. 查询优化

```python
# 使用LRU缓存热点IP（如果重复查询多）
from functools import lru_cache

@lru_cache(maxsize=100000)
def cached_query(ip):
    return db.query(ip)

# 分批查询，减少GC压力
batch_size = 10000
for i in range(0, len(ips), batch_size):
    batch = ips[i:i+batch_size]
    results = [db.query(ip) for ip in batch]
    process(results)  # 立即处理，释放内存
```

---

### 3. 并发优化

```bash
# 启动4个worker进程
uvicorn app.main:app --workers 4

# 或使用gunicorn
gunicorn -w 4 -k uvicorn.workers.UvicornWorker app.main:app
```

---

### 4. 硬件建议

| 场景 | CPU | 内存 | 存储 |
|-----|-----|------|------|
| 测试/开发 | 2核 | 1GB | 10GB |
| 小规模API | 4核 | 4GB | 50GB |
| 大规模批处理 | 16核+ | 16GB+ | 100GB+ |
| 生产API | 8核+ | 8GB+ | 100GB SSD |

---

## 常见问题

### Q1: 数据多久更新一次？

**答：**
- ASN数据：每日更新
- 国家数据：每日更新
- 城市数据：每月更新

**建议：**每周运行一次 `./scripts/update_data.sh`

---

### Q2: 支持IPv6吗？

**答：**支持！下载时选择IPv6数据即可。

```bash
# 更新脚本会询问是否下载IPv6数据
./scripts/update_data.sh
```

---

### Q3: 数据准确性如何？

**答：**
- 国家级别：~99%
- 城市级别：85-95%
- ASN/运营商：~99%
- 云服务商识别：95%+（主流云厂商）

---

### Q4: 可以商用吗？

**答：**可以，但需遵守数据源许可证：

- DB-IP: CC BY 4.0（需署名）
- GeoLite2: CC BY-SA 4.0（需署名）
- 商业用途建议咨询法律意见

---

### Q5: 数据文件可以复制到其他服务器使用吗？

**答：**完全可以！这正是设计目的。

```bash
# 在服务器A下载
cd ip-profile-service
./scripts/update_data.sh

# 复制到其他服务器
scp -r data/ user@server-b:/path/to/ip-profile-service/

# 在服务器B直接使用，无需再次下载
```

**注意：**数据文件大约150MB，传输很快。

---

### Q6: 如何处理查询失败的IP？

**答：**失败原因通常有：

1. **IP格式错误** - 检查IP格式（如256.1.1.1）
2. **私有IP** - 10.x.x.x, 192.168.x.x 等不在数据库
3. **保留IP** - 127.0.0.1 等特殊地址

```python
# 在代码中处理
result = db.query(ip)
if result['location'] is None:
    print(f"No location data for {ip}")
    # 可能是私有IP或格式错误
```

---

### Q7: 查询速度不够快怎么办？

**答：**优化方案（从高到低）：

1. **使用Python直接调用**（避免HTTP开销）
2. **添加Redis缓存**（减少重复查询）
3. **多进程并行**（利用多核CPU）
4. **使用更快的存储**（NVMe SSD）
5. **升级服务器**（更多内存，更快CPU）

---

### Q8: 如何验证数据完整性？

**答：**

```bash
# 检查文件大小
ls -lh data/*.csv

# 检查行数（应该有数十万行）
wc -l data/*.csv

# 测试知名IP
echo "8.8.8.8" | python -c "
import sys
sys.path.insert(0, '.')
from app.database import IPDatabase
db = IPDatabase()
db.load_location_data('data/dbip-country-ipv4.csv')
result = db.query('8.8.8.8')
print(result['location'].country)  # 应该输出 US
"
```

---

### Q9: 如何将数据库迁移到其他语言项目？

**答：**三种方式：

1. **使用CSV文件**
   - 加载CSV到自己的程序
   - 实现二分查找算法
   - 示例：见 DATABASE_DESIGN.md

2. **转换为MMDB格式**
   ```bash
   # 使用mmdbctl工具转换
   mmdbctl import csv data.csv output.mmdb
   ```

3. **使用REST API**
   - 部署Python服务
   - 其他语言通过HTTP调用

---

### Q10: 启动时报 "ModuleNotFoundError: No module named 'app'"

**答：**在ip-profile-service目录下运行，确保Python路径正确。

```bash
cd ip-profile-service
export PYTHONPATH=$(pwd)
python -m app.main
```

---

## 📚 快速参考

### 命令速查表

```bash
# 下载数据
./scripts/update_data.sh

# 启动服务
python -m app.main

# 测试查询
./scripts/test_query.py

# 批量查询
python batch_query.py -i ips.txt -o result.csv

# 健康检查
curl http://localhost:8080/health

# 查询单个IP
curl http://localhost:8080/api/v1/ip/8.8.8.8

# 批量查询API
curl -X POST http://localhost:8080/api/v1/batch \
  -H "Content-Type: application/json" \
  -d '{"ips":["8.8.8.8","1.1.1.1"]}'
```

---

## 📖 更多文档

- **快速开始**: `QUICKSTART.md`
- **完整文档**: `README.md`
- **数据库原理**: `DATABASE_DESIGN.md`
