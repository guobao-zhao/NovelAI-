# NovelAI+ 

**AI驱动的智能小说创作辅助系统** - 让经典的力量提升你的写作

一个基于大模型的智能小说创作辅助系统，帮助作者提升写作水平到经典小说水准。

## 功能特性

- 📚 **经典学习**：上传经典小说章节，AI自动提炼写作风格和技巧
- 🎨 **智能改造**：AI学习经典后，改进你的章节，提升文笔和质量
- 🔄 **对比阅读**：原文与改造版本对比展示，清晰看到改进之处
- ✍️ **在线编辑**：支持在线修改和调整改造后的内容
- 📤 **一键发布**：确认无误后直接发布到个人账户

## 技术栈

- **后端**：FastAPI + SQLAlchemy + MySQL
- **前端**：Vue.js 3 + Element Plus
- **AI**：OpenAI API / 通义千问 / 文心一言
- **Python**：3.9+

## 快速开始

### 1. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\\Scripts\\activate

# 安装Python依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的配置
# - 数据库连接信息
# - AI模型API密钥
```

### 3. 初始化数据库

```bash
# 创建数据库
mysql -u root -p -e "CREATE DATABASE shengdi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 运行数据库迁移
python backend/init_db.py
```

### 4. 启动后端服务

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

后端API文档：http://localhost:8000/docs

### 5. 启动前端服务

```bash
cd frontend
npm install
npm run dev
```

前端界面：http://localhost:5173

## 项目结构

```
shengdi/
├── backend/                # 后端代码
│   ├── main.py            # FastAPI应用入口
│   ├── models.py          # 数据库模型
│   ├── database.py        # 数据库配置
│   ├── api/               # API路由
│   ├── services/          # 业务逻辑
│   └── utils/             # 工具函数
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── views/        # 页面组件
│   │   ├── components/   # 通用组件
│   │   ├── api/          # API调用
│   │   └── router/       # 路由配置
│   └── package.json
├── uploads/               # 文件上传目录
├── requirements.txt       # Python依赖
├── .env.example          # 环境变量模板
├── PRD.md                # 产品需求文档
└── README.md             # 项目说明
```

## 使用流程

1. **培养AI作家**
   - 上传经典小说章节（支持txt、docx、pdf格式）
   - 系统自动分析提炼写作风格和技巧
   - 构建个性化的写作知识库

2. **改造你的章节**
   - 上传你自己创作的章节
   - 选择参考的经典风格
   - AI自动生成改造版本

3. **审阅和发布**
   - 对比原文和改造版本
   - 在线编辑调整
   - 确认后发布到个人账户

## 开发计划

- [x] 项目初始化和架构搭建
- [ ] 经典小说上传和分析功能
- [ ] 用户章节改造功能
- [ ] 对比阅读界面
- [ ] 发布管理功能
- [ ] 多风格切换
- [ ] 批量处理

## 许可证

MIT License

## 联系方式

如有问题或建议，欢迎提Issue。

