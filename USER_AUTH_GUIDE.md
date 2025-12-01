# 用户认证和AI配置隔离 - 使用指南

## 📋 功能概述

本次更新实现了完整的用户认证系统和大模型配置隔离功能，主要特性包括：

1. ✅ **用户注册登录**：支持用户注册和JWT Token认证
2. ✅ **AI配置隔离**：每个用户可以配置自己的大模型（阿里百炼、OpenAI等）
3. ✅ **权限隔离**：用户只能访问和修改自己的数据
4. ✅ **多配置管理**：支持添加多个AI配置，灵活切换
5. ✅ **安全加密**：API Key加密存储，密码BCrypt加密

---

## 🚀 快速开始

### 1. 执行数据库迁移

```bash
# 连接到MySQL数据库
mysql -u root -p shengdi

# 执行迁移脚本
source migrate_user_auth.sql
```

**迁移内容：**
- 为 `users` 表添加 `password_hash` 和 `is_active` 字段
- 创建 `user_ai_configs` 表用于存储用户的AI配置

### 2. 重启后端服务

```bash
cd backend
source ../venv/bin/activate
python main.py
```

### 3. 前端无需额外配置

前端API已自动集成Token管理，会自动：
- 在请求头中添加 `Authorization: Bearer <token>`
- 处理401错误并跳转到登录页
- 从localStorage读取和存储token

---

## 🔐 用户认证流程

### 用户注册

**接口：** `POST /api/auth/register`

```typescript
// 前端调用示例
import { authAPI } from '@/api'

const register = async () => {
  try {
    const response = await authAPI.register({
      username: 'zhangsan',
      email: 'zhangsan@example.com',
      password: 'password123'
    })
    console.log('注册成功:', response)
  } catch (error) {
    console.error('注册失败:', error)
  }
}
```

**响应：**
```json
{
  "user_id": 1,
  "username": "zhangsan",
  "email": "zhangsan@example.com",
  "is_active": true,
  "created_at": "2025-11-28 10:00:00"
}
```

### 用户登录

**接口：** `POST /api/auth/login`

```typescript
const login = async () => {
  try {
    const response = await authAPI.login({
      username: 'zhangsan',
      password: 'password123'
    })
    
    // 保存token到localStorage
    localStorage.setItem('access_token', response.access_token)
    
    console.log('登录成功')
  } catch (error) {
    console.error('登录失败:', error)
  }
}
```

**响应：**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 获取当前用户信息

**接口：** `GET /api/user/me`

```typescript
const getUserInfo = async () => {
  const userInfo = await authAPI.getCurrentUser()
  console.log('当前用户:', userInfo)
}
```

---

## 🤖 AI配置管理

### 1. 获取配置列表

```typescript
import { aiConfigAPI } from '@/api'

const configs = await aiConfigAPI.getConfigs()
```

**响应示例：**
```json
[
  {
    "config_id": 1,
    "provider": "dashscope",
    "model_name": "qwen3-max-preview",
    "api_base_url": null,
    "config_name": "阿里百炼-通义千问",
    "is_active": true,
    "created_at": "2025-11-28 10:00:00",
    "updated_at": "2025-11-28 10:00:00",
    "api_key_masked": "sk-****1234"
  }
]
```

### 2. 创建新配置

```typescript
const createConfig = async () => {
  const config = await aiConfigAPI.createConfig({
    provider: 'dashscope',  // 'openai', 'dashscope', 'wenxin'
    api_key: 'sk-xxx',
    model_name: 'qwen3-max-preview',
    config_name: '我的通义千问配置'
  })
  console.log('配置创建成功:', config)
}
```

**支持的Provider：**
- `dashscope`：阿里百炼（通义千问）
- `openai`：OpenAI（或兼容OpenAI的API）
- `wenxin`：百度文心（暂未完全实现）

### 3. 激活配置

```typescript
// 激活指定配置，同时停用其他配置
await aiConfigAPI.activateConfig(configId)
```

### 4. 测试配置

在保存前测试配置是否有效：

```typescript
const testConfig = async () => {
  const result = await aiConfigAPI.testConfig({
    provider: 'dashscope',
    api_key: 'sk-xxx',
    model_name: 'qwen3-max-preview'
  })
  
  if (result.success) {
    console.log('配置有效')
  } else {
    console.error('配置无效:', result.message)
  }
}
```

### 5. 更新配置

```typescript
await aiConfigAPI.updateConfig(configId, {
  api_key: 'new-api-key',  // 可选
  model_name: 'qwen-plus',  // 可选
  config_name: '新名称'      // 可选
})
```

### 6. 删除配置

```typescript
await aiConfigAPI.deleteConfig(configId)
```

---

## 🔧 后端集成说明

### 使用用户专属AI服务

所有需要调用大模型的API接口都已经改造为使用用户配置的AI服务：

```python
from fastapi import Depends
from sqlalchemy.orm import Session
from utils.auth import get_current_user
from services.ai_service import get_user_ai_service
from models import User

@router.post("/some-ai-endpoint")
async def some_ai_function(
    current_user: User = Depends(get_current_user),  # 获取当前用户
    db: Session = Depends(get_db)
):
    # 获取用户专属的AI服务
    user_ai_service = get_user_ai_service(current_user.user_id, db)
    
    # 使用用户的AI服务调用大模型
    result = await user_ai_service.analyze_classic_chapter(content)
    
    return result
```

### 向后兼容

系统保留了全局 `ai_service` 实例，用于：
- 向后兼容（如果有未修改的代码）
- 使用系统默认配置（从环境变量读取）

---

## 🎨 前端页面建议

### 1. 登录注册页面

需要创建以下页面：
- `/login` - 登录页面
- `/register` - 注册页面

### 2. 用户中心页面

建议创建 `/user/profile` 页面，包含：
- 用户信息展示
- AI配置管理界面
  - 配置列表
  - 添加新配置
  - 激活/测试/删除配置

### 3. 示例Vue组件

```vue
<template>
  <div class="ai-config-manager">
    <h2>我的AI配置</h2>
    
    <!-- 配置列表 -->
    <div v-for="config in configs" :key="config.config_id" class="config-item">
      <div class="config-info">
        <h3>{{ config.config_name }}</h3>
        <p>Provider: {{ config.provider }}</p>
        <p>Model: {{ config.model_name }}</p>
        <p>API Key: {{ config.api_key_masked }}</p>
        <span v-if="config.is_active" class="badge active">当前使用</span>
      </div>
      <div class="config-actions">
        <button v-if="!config.is_active" @click="activate(config.config_id)">
          激活
        </button>
        <button @click="deleteConfig(config.config_id)">删除</button>
      </div>
    </div>
    
    <!-- 添加新配置 -->
    <button @click="showAddDialog = true">+ 添加新配置</button>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { aiConfigAPI } from '@/api'

const configs = ref([])

onMounted(async () => {
  configs.value = await aiConfigAPI.getConfigs()
})

const activate = async (configId: number) => {
  await aiConfigAPI.activateConfig(configId)
  // 刷新列表
  configs.value = await aiConfigAPI.getConfigs()
}

const deleteConfig = async (configId: number) => {
  if (confirm('确定要删除这个配置吗？')) {
    await aiConfigAPI.deleteConfig(configId)
    configs.value = await aiConfigAPI.getConfigs()
  }
}
</script>
```

---

## 🔒 安全注意事项

### 1. API Key加密

API Key在数据库中使用 Fernet 对称加密存储。

**重要：** 生产环境请修改 `/Users/Zhuanz/code/shengdi/backend/api/user.py` 中的 `ENCRYPTION_KEY`，建议从环境变量读取：

```python
import os
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY', Fernet.generate_key())
```

### 2. JWT Secret

JWT密钥目前硬编码在 `/Users/Zhuanz/code/shengdi/backend/utils/auth.py`。

**生产环境请修改：**

```python
import os
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key')
```

### 3. Token过期时间

当前设置为7天，可在 `auth.py` 中修改：

```python
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7天
```

---

## 📝 API接口变更说明

### 已修改的接口（需要认证）

所有以下接口现在都需要在请求头中携带 `Authorization: Bearer <token>`：

**经典学习模块：**
- `POST /api/classic/create-novel`
- `POST /api/classic/novel/{novel_id}/analyze-chapter`
- `GET /api/classic/novels`
- `GET /api/classic/novel/{novel_id}/guidelines`
- `DELETE /api/classic/novel/{novel_id}`

**用户章节模块：**
- `POST /api/user-chapter/upload`
- `POST /api/user-chapter/{user_chapter_id}/revise`
- `GET /api/user-chapter/list`
- `GET /api/user-chapter/{user_chapter_id}`
- `PUT /api/user-chapter/version/{version_id}/content`
- `POST /api/user-chapter/version/{version_id}/publish`

**大纲模块：**
- `POST /api/outline/create`
- `POST /api/outline/{outline_id}/optimize`
- `GET /api/outline/list`
- `GET /api/outline/{outline_id}`
- `PUT /api/outline/{outline_id}`
- `POST /api/outline/{outline_id}/optimize-section`
- `DELETE /api/outline/{outline_id}`

**聊天模块：**
- `GET /api/chat/models`
- `POST /api/chat/send`
- `GET /api/chat/history`
- `DELETE /api/chat/history`

### 新增的接口

**认证接口：**
- `POST /api/auth/register` - 用户注册
- `POST /api/auth/login` - 用户登录
- `GET /api/user/me` - 获取当前用户信息

**AI配置接口：**
- `GET /api/user/ai-configs` - 获取配置列表
- `POST /api/user/ai-configs` - 创建配置
- `PUT /api/user/ai-configs/{config_id}` - 更新配置
- `PUT /api/user/ai-configs/{config_id}/activate` - 激活配置
- `DELETE /api/user/ai-configs/{config_id}` - 删除配置
- `POST /api/user/ai-configs/test` - 测试配置

---

## 🐛 故障排查

### 问题1：401 Unauthorized

**原因：** Token无效或过期

**解决：**
1. 检查localStorage中是否有 `access_token`
2. 重新登录获取新token
3. 检查后端 `SECRET_KEY` 是否一致

### 问题2：请先在用户中心配置并激活大模型

**原因：** 用户没有激活的AI配置

**解决：**
1. 访问用户中心
2. 添加AI配置
3. 激活配置

### 问题3：解密API Key失败

**原因：** 加密密钥不一致

**解决：**
1. 确保 `ENCRYPTION_KEY` 在所有环境中一致
2. 重新创建AI配置

### 问题4：聊天流式响应失败

**原因：** fetch请求未携带token

**解决：**
已在前端API中自动添加token，确保使用最新的 `chatAPI.sendMessage()`

---

## 📚 相关文档

- [PRD.md](./PRD.md) - 产品需求文档
- [setup.md](./setup.md) - 系统搭建文档
- [migrate_user_auth.sql](./migrate_user_auth.sql) - 数据库迁移脚本

---

## ✨ 下一步建议

1. **创建前端登录注册页面**
2. **创建用户中心和AI配置管理页面**
3. **添加用户头像和个人资料编辑**
4. **实现记住登录状态功能**
5. **添加忘记密码和邮箱验证**
6. **为API Key加密使用环境变量**
7. **添加操作日志和审计功能**

---

## 📞 技术支持

如有问题，请查看：
- 后端日志：`backend.log`
- 浏览器控制台
- 网络请求详情（查看响应状态和错误信息）

祝使用愉快！🎉

