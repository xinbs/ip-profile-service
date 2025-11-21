#!/bin/bash
# Web界面快速启动脚本

echo "=============================================="
echo "🌐 IP Profile Service - Web UI"
echo "=============================================="
echo ""

# 检查服务是否运行
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "✅ 服务正在运行"
else
    echo "❌ 服务未启动"
    echo ""
    echo "启动服务："
    echo "  python -m app.main"
    echo "或"
    echo "  docker-compose up -d"
    echo ""
    exit 1
fi

echo ""
echo "🚀 访问 Web 界面："
echo ""
echo "   http://localhost:8080"
echo ""
echo "   或直接访问："
echo "   http://localhost:8080/static/index.html"
echo ""
echo "📖 查看说明文档："
echo "   cat web/WEB_README.md"
echo ""
echo "⚡ 快速测试："
echo "   在浏览器中访问：http://localhost:8080"
echo "   然后在输入框中输入：8.8.8.8"
echo ""
echo "🎯 支持的快捷示例："
echo "   - Google DNS: 8.8.8.8"
echo "   - Cloudflare: 1.1.1.1"
echo "   - 阿里云: 47.95.47.95"
echo "   - 腾讯云: 119.29.29.29"
echo ""
echo "=============================================="
echo "✨ Web界面已就绪！"
echo "=============================================="
