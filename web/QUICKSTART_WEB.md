# Web界面快速启动

## 🚀 第一步：启动服务

### 方式1：直接启动（适合开发）

```bash
# 进入项目目录
cd ip-profile-service

# 安装依赖（如果还没安装）
pip install -r requirements.txt

# 下载数据（如果还没下载）
./scripts/update_data.sh

# 启动服务
python -m app.main
```

### 方式2：Docker启动（适合生产）

```bash
# 构建并启动
docker-compose up -d

# 等待服务启动（通常30-60秒）
docker-compose logs -f ip-profile-api
```

### 方式3：后台运行

```bash
# 使用nohup后台运行
nohup python -m app.main > server.log 2>&1 &

# 查看日志
tail -f server.log
```

## 🌐 第二步：访问Web界面

服务启动后，在浏览器中访问：

### 访问地址

- **主界面**: http://localhost:8080
- **备用地址**: http://localhost:8080/static/index.html

### 界面说明

访问后会看到：
- 左侧：查询面板（单个IP、批量IP、快捷示例）
- 右侧：查询结果（单个结果或批量结果）
- 底部：查询历史记录

## 🎯 第三步：开始查询

### 快速测试

1. 在顶部输入框输入：`8.8.8.8`
2. 按回车或点击[查询]
3. 右侧显示结果：美国-加利福尼亚-Google Cloud

### 批量查询

1. 在下方文本框输入：
   ```
   8.8.8.8
   1.1.1.1
   47.95.47.95
   119.29.29.29
   ```
2. 点击[批量查询]
3. 下方显示表格，包含4个IP的信息

### 使用快捷按钮

点击右侧的快捷示例按钮：
- [Google DNS] → 测试 8.8.8.8
- [Cloudflare] → 测试 1.1.1.1
- [阿里云] → 测试 47.95.47.95
- [腾讯云] → 测试 119.29.29.29

## 📖 界面功能详解

### 1. 单个IP查询

输入单个IP，立即获取：
- 🗺️ 地理位置（国家、省份、城市、邮编、经纬度、时区）
- 🏢 运营商信息（ASN号、组织名称、ISP）
- ☁️ 云服务商识别（AWS、阿里云、腾讯云、GCP等）

### 2. 批量IP查询

一次查询最多100个IP，显示为表格：
- 批量输入，每行一个IP
- 结果表格展示所有IP信息
- 支持导出CSV文件
- 显示查询耗时和成功率

### 3. 查询历史

自动保存最近50条查询：
- 快速重新查询历史IP
- 显示简要信息（国家、城市、运营商、云服务商）
- 支持清空历史记录

### 4. 服务状态监控

实时显示：
- ✅ 服务运行状态
- 📊 数据库记录数
- ⏱️ 运行时间

## 🎨 Web界面特性

### 现代化设计
- ✅ 基于Bootstrap 5.3的响应式布局
- ✅ 进度指示器（查询时显示）
- ✅ Toast提示消息（操作反馈）
- ✅ 图标+文字（直观易懂）
- ✅ 卡片式布局（信息层次清晰）

### 交互功能
- ⏎ 回车键快速查询
- ➕ 自动保存查询历史
- 📥 批量结果导出CSV
- 🔍 历史记录快速重新查询
- ⚡ 快捷示例一键查询

### 响应式支持
- 💻 PC端：左右布局，两栏显示
- 📱 手机端：上下布局，单列显示
- 📲 平板端：自适应布局

## 🔍 查看API文档

除了Web界面，还可以查看原始API：

- **Swagger文档**: http://localhost:8080/docs
- **ReDoc文档**: http://localhost:8080/redoc

## 🐛 常见问题

### ❌ 访问localhost:8080显示错误

**原因1**: 服务未启动
```bash
# 检查服务状态
curl http://localhost:8080/health

# 如果失败，启动服务
python -m app.main
```

**原因2**: 端口被占用
```bash
# 检查端口占用
lsof -i :8080

# 使用其他端口
python -m app.main  # 修改代码中的端口
```

**原因3**: Web目录不存在
```bash
# 检查目录
ls -lh web/

# 应该看到：index.html  css/  js/
```

### ❌ Web界面加载但查询失败

**原因1**: 数据文件不存在
```bash
# 检查数据文件
ls -lh data/dbip-country-ipv4.csv
ls -lh data/asn-ipv4.csv

# 如果不存在，下载数据
./scripts/update_data.sh
```

**原因2**: 数据库未加载
- 查看服务启动日志
- 确认看到 "✅ Service is ready!"

### ❌ 查询结果显示不全

**正常现象**: 部分IP可能缺失某些信息（如：城市数据不完整）

### ❌ 批量查询报错

**原因**: 超过100个IP限制
**解决**: 分批次查询，每次≤100个

### ❓ 其他问题

1. 查看日志：`cat server.log` 或 `docker-compose logs`
2. 运行测试：`./scripts/test_query.py`
3. 检查网络：`ping -c 3 localhost`

## 📊 性能指标

Web界面性能：
- 单个IP查询：< 1ms（服务器处理）
- Web界面渲染：< 100ms（前端渲染）
- 批量100IP：~1秒（网络+处理+渲染）
- 界面加载：< 2秒（首次加载）

## 🎯 高级功能

### 自定义主题

编辑 `web/css/style.css`，修改CSS变量：

```css
:root {
  --primary-color: #0d6efd;  /* 改成你喜欢的颜色 */
}
```

然后重启服务。

### 添加新功能

在 `web/js/app.js` 中添加：

```javascript
// 添加新按钮事件
document.getElementById('newBtn').addEventListener('click', () => {
  // 你的代码
});
```

### 自定义数据源

修改 `web/js/app.js` 中的 `baseUrl`：

```javascript
this.config = {
  baseUrl: 'http://your-server:8080',  // 改成你的服务器地址
  maxBatchSize: 100,
  storageKey: 'ipQueryHistory'
};
```

### 查看浏览器控制台

在浏览器中：
- 按 F12 打开开发者工具
- 切换到 Console 标签
- 查看JavaScript错误和日志

## 📚 相关文档

- [Web界面详细说明](WEB_README.md) - Web界面完整文档
- [项目README](../README.md) - 项目整体说明
- [快速开始](../QUICKSTART.md) - 项目快速入门
- [API文档](http://localhost:8080/docs) - 自动生成的API文档

## 💡 快速测试示例

```bash
# 启动服务后，在浏览器控制台测试
fetch('http://localhost:8080/api/v1/ip/8.8.8.8')
  .then(r => r.json())
  .then(console.log)

# 批量查询
fetch('http://localhost:8080/api/v1/batch', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify({ips: ['8.8.8.8', '1.1.1.1']})
}).then(r => r.json()).then(console.log)
```

## 🎉 开始使用

现在，你已经准备好使用 Web 界面了！

```bash
# 1. 启动服务
python -m app.main

# 2. 打开浏览器
# 访问：http://localhost:8080

# 3. 开始查询IP
# 试试查询 8.8.8.8
```

**享受可视化的IP查询体验！** 🚀
