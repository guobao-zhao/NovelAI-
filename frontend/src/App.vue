<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <el-container class="app-container">
    <el-header class="app-header">
      <div class="header-content">
        <div class="logo">
          <el-icon :size="32" color="#409EFF"><Reading /></el-icon>
          <h1>NovelAI+ ✨</h1>
        </div>
        <el-menu
          mode="horizontal"
          :ellipsis="false"
          router
          class="header-menu"
        >
          <el-menu-item index="/">首页</el-menu-item>
          <el-menu-item index="/classic">经典学习</el-menu-item>
          <el-menu-item index="/outline">大纲优化</el-menu-item>
          <el-menu-item index="/my-chapters">我的章节</el-menu-item>
          <el-menu-item index="/chat">AI助手</el-menu-item>
        </el-menu>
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
</style>
