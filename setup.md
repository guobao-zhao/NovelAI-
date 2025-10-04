# 圣地 - 项目安装和启动指南

## 📋 前置要求

1. **Python 3.9+**
   ```bash
   python3 --version
   ```

2. **Node.js 16+**
   ```bash
   node --version
   npm --version
   ```

3. **MySQL 5.7+ / 8.0+**
   - 确保MySQL服务已启动
   - 记住你的root密码

## 🚀 快速开始

### 方法一：使用启动脚本（推荐）

```bash
# 给启动脚本添加执行权限
chmod +x start.sh

# 运行启动脚本
./start.sh
```

### 方法二：手动启动

#### 1. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件
vi .env  # 或使用其他编辑器
```

**必须配置的内容：**
```env
# 数据库配置（修改为你的MySQL密码）
DATABASE_URL=mysql+pymysql://root:你的密码@localhost:3306/shengdi

# AI模型配置（至少配置一个）
OPENAI_API_KEY=sk-ee75349d8f3a4f3d9b97400937d8e4a6
# 或
DASHSCOPE_API_KEY=你的阿里通义千问密钥
```

#### 2. 创建数据库

```bash
# 登录MySQL
mysql -u root -p

# 创建数据库
CREATE DATABASE shengdi CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
exit;
```

#### 3. 安装后端依赖

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # Mac/Linux
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

#### 4. 初始化数据库

```bash
python backend/init_db.py
```

#### 5. 启动后端服务

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

后端服务地址：
- API: http://localhost:8000
- API文档: http://localhost:8000/docs

#### 6. 安装前端依赖（新终端窗口）

```bash
cd frontend
npm install
```

#### 7. 启动前端服务

```bash
npm run dev
```

前端地址：http://localhost:5173

## 🎯 使用流程

### 1. 上传经典小说

1. 点击"经典学习"菜单
2. 点击"上传经典章节"
3. 填写小说信息并上传文件（支持txt、docx、pdf）
4. 等待AI分析完成

### 2. 上传你的章节

1. 点击"我的章节"菜单
2. 点击"上传新章节"
3. 直接粘贴文本或上传文件

### 3. AI改造章节

1. 在"我的章节"中选择要改造的章节
2. 点击"开始改造"
3. 可选：选择参考的经典小说风格
4. 等待AI改造完成

### 4. 对比和发布

1. 使用对比模式查看原文和改造后的差异
2. 满意后点击"发布此版本"
3. 填写发布平台链接（可选）

## ⚙️ 配置说明

### AI模型配置

项目支持多种大模型，选择其一配置即可：

#### OpenAI (推荐)
```env
OPENAI_API_KEY=sk-xxx
OPENAI_MODEL=gpt-4  # 或 gpt-3.5-turbo
```

#### 阿里通义千问
```env
DASHSCOPE_API_KEY=sk-xxx
```

#### 百度文心一言
```env
WENXIN_API_KEY=xxx
WENXIN_SECRET_KEY=xxx
```

**注意：** 如果未配置API密钥，系统会使用演示模式，返回示例数据。

### 文件上传配置

```env
UPLOAD_DIR=./uploads         # 上传目录
MAX_FILE_SIZE=10485760      # 最大文件大小（10MB）
```

## 🐛 常见问题

### 1. 数据库连接失败

**错误信息：** `Can't connect to MySQL server`

**解决方法：**
- 确保MySQL服务已启动
- 检查.env中的数据库配置是否正确
- 确认数据库已创建

### 2. 端口被占用

**错误信息：** `Address already in use`

**解决方法：**
```bash
# 查找占用8000端口的进程
lsof -i :8000

# 杀死进程
kill -9 <PID>
```

### 3. AI调用失败

**错误信息：** `AI分析出错`

**解决方法：**
- 检查API密钥是否正确
- 确认API账户有足够余额
- 检查网络连接

### 4. 前端无法连接后端

**错误信息：** `Network Error`

**解决方法：**
- 确认后端服务已启动（http://localhost:8000）
- 检查CORS配置
- 查看浏览器控制台错误信息

## 📚 技术栈

- **后端：** Python 3.9+ / FastAPI / SQLAlchemy / MySQL
- **前端：** Vue.js 3 / TypeScript / Element Plus
- **AI：** OpenAI API / 阿里通义千问 / 百度文心一言

## 📝 开发说明

### 后端开发

```bash
cd backend

# 运行开发服务器
uvicorn main:app --reload

# 查看API文档
# 访问 http://localhost:8000/docs
```

### 前端开发

```bash
cd frontend

# 运行开发服务器
npm run dev

# 构建生产版本
npm run build
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

