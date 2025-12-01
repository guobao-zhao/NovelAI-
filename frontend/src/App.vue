<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { RouterLink, RouterView, useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

const router = useRouter()
const route = useRoute()
const userInfo = ref<any>(null)
const isLoggedIn = ref(false)

// 加载用户信息和登录状态
const loadUserInfo = () => {
  const token = localStorage.getItem('access_token')
  const userInfoStr = localStorage.getItem('user_info')
  
  isLoggedIn.value = !!token
  
  if (userInfoStr) {
    try {
      userInfo.value = JSON.parse(userInfoStr)
    } catch (e) {
      console.error('解析用户信息失败:', e)
      userInfo.value = null
    }
  } else {
    userInfo.value = null
  }
  
  console.log('🔄 状态更新:', { isLoggedIn: isLoggedIn.value, userInfo: userInfo.value })
}

// 监听路由变化，重新加载用户信息
watch(() => route.path, () => {
  loadUserInfo()
}, { immediate: true })

// 处理下拉菜单命令
const handleCommand = (command: string) => {
  if (command === 'profile') {
    router.push('/profile')
  } else if (command === 'logout') {
    handleLogout()
  }
}

// 退出登录
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '确认退出', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning'
    })

    localStorage.removeItem('access_token')
    localStorage.removeItem('user_info')
    userInfo.value = null
    ElMessage.success('已退出登录')
    router.push('/login')
  } catch (error) {
    // 用户取消
  }
}

onMounted(() => {
  // 初始加载
  loadUserInfo()
  
  // 监听storage事件（多标签页同步）
  window.addEventListener('storage', () => {
    console.log('📡 检测到storage变化，重新加载用户信息')
    loadUserInfo()
  })
  
  // 监听自定义事件（同一标签页内的状态更新）
  window.addEventListener('user-logged-in', () => {
    console.log('👤 检测到登录事件')
    loadUserInfo()
  })
})
</script>

<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-content">
        <div class="logo">
          <el-icon :size="32" color="#409EFF"><Reading /></el-icon>
          <h1>NovelAI+ ✨</h1>
        </div>
        
        <div class="header-right">
          <el-menu
            mode="horizontal"
            :ellipsis="false"
            router
            class="header-menu"
          >
            <el-menu-item index="/">首页</el-menu-item>
            <el-menu-item v-if="isLoggedIn" index="/classic">经典学习</el-menu-item>
            <el-menu-item v-if="isLoggedIn" index="/outline">大纲优化</el-menu-item>
            <el-menu-item v-if="isLoggedIn" index="/my-chapters">我的章节</el-menu-item>
            <el-menu-item v-if="isLoggedIn" index="/chat">AI助手</el-menu-item>
          </el-menu>

          <!-- 用户菜单 -->
          <div class="user-menu">
            <template v-if="isLoggedIn">
              <el-dropdown @command="handleCommand">
                <div class="user-info-trigger">
                  <el-avatar :size="32">
                    <el-icon><User /></el-icon>
                  </el-avatar>
                  <span class="username">{{ userInfo?.username }}</span>
                  <el-icon><ArrowDown /></el-icon>
                </div>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="profile">
                      <el-icon><User /></el-icon>
                      个人中心
                    </el-dropdown-item>
                    <el-dropdown-item command="logout" divided>
                      <el-icon><SwitchButton /></el-icon>
                      退出登录
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </template>
            <template v-else>
              <el-button type="primary" @click="router.push('/login')">
                登录
              </el-button>
              <el-button @click="router.push('/register')">
                注册
              </el-button>
            </template>
          </div>
        </div>
      </div>
    </el-header>
    
    <el-main class="app-main">
      <RouterView />
    </el-main>
    
    <el-footer class="app-footer">
      <p>© 2025 圣地 - 小说创作AI辅助系统 | 让AI帮你成为更好的作家</p>
    </el-footer>
  </el-container>
</template>

<style>
/* 全局样式，移除 scoped 以确保生效 */
:root {
  --el-main-padding: 30px 0 !important;
}

body, html {
  margin: 0;
  padding: 0;
  width: 100%;
  overflow-x: hidden;
}

.app-container {
  min-height: 100vh;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  width: 100% !important;
}

.app-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0 !important;
  height: 70px !important;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  width: 100% !important;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 100%;
  width: 100%;
  padding: 0 60px;
  box-sizing: border-box;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
  color: white;
}

.logo h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}

.header-menu {
  background: transparent;
  border: none;
}

.header-menu .el-menu-item {
  color: rgba(255, 255, 255, 0.9);
  border-bottom: 3px solid transparent;
}

.header-menu .el-menu-item:hover,
.header-menu .el-menu-item.is-active {
  background: rgba(255, 255, 255, 0.1) !important;
  color: white;
  border-bottom-color: white;
}

/* 关键：强制覆盖 Element Plus 的 el-main 默认样式 */
.el-main.app-main {
  width: 100% !important;
  padding: 30px 0 !important;
  min-height: calc(100vh - 130px);
  max-width: none !important;
  margin: 0 !important;
}

.app-footer {
  background: rgba(255, 255, 255, 0.9);
  text-align: center;
  color: #666;
  height: 60px !important;
  line-height: 60px;
  box-shadow: 0 -2px 12px rgba(0, 0, 0, 0.05);
  width: 100% !important;
}

.app-footer p {
  margin: 0;
}

/* 用户菜单样式 */
.user-menu {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-info-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 8px 12px;
  border-radius: 8px;
  transition: background 0.3s;
  color: white;
}

.user-info-trigger:hover {
  background: rgba(255, 255, 255, 0.1);
}

.username {
  font-size: 14px;
  font-weight: 500;
  max-width: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
