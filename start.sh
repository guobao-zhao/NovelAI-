#!/bin/bash

echo "========================================="
echo "  圣帝雪莲 - 小说创作AI辅助系统启动脚本"
echo "========================================="
echo ""

# 检查.env文件
if [ ! -f ".env" ]; then
    echo "⚠️  警告：未找到.env文件，正在创建..."
    cp .env.example .env
    echo "✅ 已创建.env文件，请编辑填入你的配置信息"
    echo ""
fi

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建Python虚拟环境..."
    python3 -m venv venv
    echo "✅ 虚拟环境创建完成"
    echo ""
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 安装Python依赖
echo "📦 安装Python依赖..."
pip install -q -r requirements.txt

# 检查MySQL连接并初始化数据库
echo ""
echo "🗄️  初始化数据库..."
python backend/init_db.py

# 启动后端服务（后台运行）
echo ""
echo "🚀 启动后端服务..."
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# 等待后端启动
sleep 3

# 启动前端服务
echo "🎨 启动前端服务..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "========================================="
echo "✅ 服务启动成功！"
echo "========================================="
echo ""
echo "📍 后端API：http://localhost:8000"
echo "📍 API文档：http://localhost:8000/docs"
echo "📍 前端界面：http://localhost:5173"
echo ""
echo "💡 提示："
echo "  - 后端进程PID: $BACKEND_PID"
echo "  - 前端进程PID: $FRONTEND_PID"
echo "  - 按 Ctrl+C 停止服务"
echo ""

# 等待用户中断
wait

