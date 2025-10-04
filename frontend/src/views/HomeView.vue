<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

const features = [
  {
    icon: 'Reading',
    title: '经典学习',
    description: '上传经典小说章节，AI自动提炼写作风格、技巧、人物刻画和剧情设定',
    path: '/classic',
    color: '#409EFF'
  },
  {
    icon: 'Document',
    title: '大纲优化',
    description: 'AI深度优化小说大纲，完善世界观、实力体系、角色设定，确保逻辑严密',
    path: '/outline',
    color: '#9C27B0'
  },
  {
    icon: 'Edit',
    title: '智能改造',
    description: 'AI学习经典后，改进你的章节，提升文笔和质量到经典水准',
    path: '/my-chapters',
    color: '#67C23A'
  },
  {
    icon: 'DocumentCopy',
    title: '对比阅读',
    description: '原文与改造版本对比展示，清晰看到改进之处，支持再次改造',
    path: '/my-chapters',
    color: '#E6A23C'
  },
  {
    icon: 'Upload',
    title: '一键发布',
    description: '确认无误后直接发布到个人账户，让读者阅读',
    path: '/my-chapters',
    color: '#F56C6C'
  }
]

const goTo = (path: string) => {
  router.push(path)
}
</script>

<template>
  <div class="home-container">
    <!-- 欢迎区域 -->
    <div class="welcome-section">
      <el-card class="welcome-card" shadow="hover">
        <div class="welcome-content">
          <el-icon :size="80" color="#667eea"><Reading /></el-icon>
          <h1>欢迎使用 NovelAI+</h1>
          <p class="subtitle">让AI帮你成为更好的小说作家</p>
          <p class="description">
            通过学习经典小说的写作风格和技巧，AI将帮助你提升作品质量，
            让你的章节达到经典小说的水准。
          </p>
          <div class="action-buttons">
            <el-button type="primary" size="large" @click="goTo('/classic')">
              <el-icon><Upload /></el-icon>
              开始学习经典
            </el-button>
            <el-button size="large" @click="goTo('/my-chapters')">
              <el-icon><Edit /></el-icon>
              我的章节
            </el-button>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 功能特性 -->
    <div class="features-section">
      <h2 class="section-title">核心功能</h2>
      <div class="features-grid">
        <el-card 
          v-for="feature in features" 
          :key="feature.title" 
          class="feature-card" 
          shadow="hover" 
          @click="goTo(feature.path)"
        >
          <div class="feature-icon" :style="{ backgroundColor: feature.color + '20' }">
            <el-icon :size="50" :color="feature.color">
              <component :is="feature.icon" />
            </el-icon>
          </div>
          <h3>{{ feature.title }}</h3>
          <p>{{ feature.description }}</p>
        </el-card>
      </div>
    </div>

    <!-- 使用流程 -->
    <div class="workflow-section">
      <h2 class="section-title">使用流程</h2>
      <el-steps :active="3" align-center finish-status="success">
        <el-step title="上传经典" description="上传经典小说章节供AI学习" />
        <el-step title="分析提炼" description="AI提炼写作风格和技巧" />
        <el-step title="上传章节" description="上传你自己创作的章节" />
        <el-step title="智能改造" description="AI改进你的章节质量" />
        <el-step title="审阅发布" description="对比阅读后发布作品" />
      </el-steps>
    </div>
  </div>
</template>

<style scoped>
.home-container {
  width: 100%;
  padding: 0 60px;
  box-sizing: border-box;
}

.welcome-section {
  margin-bottom: 50px;
}

.welcome-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: white;
}

.welcome-content {
  text-align: center;
  padding: 60px 40px;
}

.welcome-content h1 {
  font-size: 52px;
  margin: 20px 0 15px;
  font-weight: 700;
}

.subtitle {
  font-size: 28px;
  margin-bottom: 25px;
  opacity: 0.95;
}

.description {
  font-size: 18px;
  line-height: 2;
  max-width: 900px;
  margin: 0 auto 40px;
  opacity: 0.9;
}

.action-buttons {
  display: flex;
  gap: 15px;
  justify-content: center;
}

.section-title {
  text-align: center;
  font-size: 36px;
  margin-bottom: 40px;
  color: #333;
  font-weight: 600;
}

.features-section {
  margin-bottom: 60px;
}

.features-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 30px;
}

@media (max-width: 1400px) {
  .features-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 992px) {
  .features-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .features-grid {
    grid-template-columns: 1fr;
  }
}

.feature-card {
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
  padding: 40px 30px;
  min-height: 320px;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.feature-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 16px 32px rgba(0, 0, 0, 0.15);
}

.feature-icon {
  width: 110px;
  height: 110px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 30px;
  transition: all 0.3s;
}

.feature-card:hover .feature-icon {
  transform: scale(1.1);
}

.feature-card h3 {
  font-size: 26px;
  margin-bottom: 20px;
  color: #333;
  font-weight: 600;
}

.feature-card p {
  color: #666;
  line-height: 2;
  font-size: 16px;
}

.workflow-section {
  background: white;
  padding: 40px;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}
</style>
