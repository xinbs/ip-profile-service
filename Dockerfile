# Dockerfile for IP Profile Service
FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DATA_DIR=/app/data
ENV PORT=3080

# 安装系统依赖（包含gunzip用于解压城市数据）
RUN apt-get update && apt-get install -y \
    curl \
    gzip \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 创建数据目录
RUN mkdir -p /app/data

# 安装数据更新脚本
# 安装数据更新脚本和自动更新守护进程
COPY scripts/update_data_fixed.sh /app/
COPY scripts/auto_update_daemon.sh /app/
COPY scripts/start.sh /app/

RUN chmod +x /app/update_data_fixed.sh && \
    chmod +x /app/auto_update_daemon.sh && \
    chmod +x /app/start.sh

# 复制应用代码和 Web 界面
COPY app/ ./app/
COPY web/ ./web/

# 暴露端口
EXPOSE 3080

# 健康检查
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:3080/health || exit 1

# 启动命令
CMD ["/app/start.sh"]
