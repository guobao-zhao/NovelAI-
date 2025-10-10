<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { userChapterAPI } from '../api'

const router = useRouter()

const uploadDialogVisible = ref(false)
const uploadForm = ref({
  chapterTitle: '',
  content: '',
  file: null as File | null
})
const uploading = ref(false)
const uploadMode = ref<'file' | 'text'>('text')

const chapters = ref<any[]>([])
const loading = ref(false)

// 计算字数
const wordCount = computed(() => uploadForm.value.content.length)

// 获取章节列表
const fetchChapters = async () => {
  loading.value = true
  try {
    const data = await userChapterAPI.getList() as any
    chapters.value = data
  } catch (error) {
    ElMessage.error('获取章节列表失败')
  } finally {
    loading.value = false
  }
}

// 处理文件选择
const handleFileChange = (file: any) => {
  uploadForm.value.file = file.raw
  return false
}

// 上传章节
const handleUpload = async () => {
  if (!uploadForm.value.chapterTitle) {
    ElMessage.warning('请输入章节标题')
    return
  }

  if (uploadMode.value === 'text' && !uploadForm.value.content) {
    ElMessage.warning('请输入章节内容')
    return
  }

  if (uploadMode.value === 'file' && !uploadForm.value.file) {
    ElMessage.warning('请选择文件')
    return
  }

  const formData = new FormData()
  formData.append('chapter_title', uploadForm.value.chapterTitle)
  
  if (uploadMode.value === 'text') {
    formData.append('content', uploadForm.value.content)
  } else {
    formData.append('file', uploadForm.value.file!)
  }

  uploading.value = true
  try {
    await userChapterAPI.uploadChapter(formData)
    ElMessage.success('上传成功！')
    uploadDialogVisible.value = false
    uploadForm.value = { chapterTitle: '', content: '', file: null }
    fetchChapters()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '上传失败')
  } finally {
    uploading.value = false
  }
}

// 跳转到改造页面
const goToRevise = (chapterId: number) => {
  router.push(`/revise/${chapterId}`)
}

onMounted(() => {
  fetchChapters()
})
</script>

<template>
  <div class="my-chapters-container">
    <div class="page-header">
      <div class="header-left">
        <el-icon :size="32" color="#409EFF"><Document /></el-icon>
        <div class="header-text">
          <h1>我的章节</h1>
          <p class="subtitle">管理你的原创作品，使用AI进行智能润色</p>
        </div>
      </div>
      <el-button type="primary" size="large" @click="uploadDialogVisible = true">
        <el-icon><Upload /></el-icon>
        上传章节
      </el-button>
    </div>

    <!-- 章节列表 -->
    <div class="chapters-section" v-loading="loading">
      <div class="chapters-grid" v-if="chapters.length > 0">
        <el-card 
          v-for="chapter in chapters" 
          :key="chapter.user_chapter_id" 
          class="chapter-card"
          :class="{ 'has-versions': chapter.version_count > 0 }"
          shadow="hover"
        >
          <div class="chapter-content">
            <div class="chapter-icon">
              <el-icon :size="50"><EditPen /></el-icon>
            </div>
            
            <div class="chapter-info">
              <h3 class="chapter-title">{{ chapter.chapter_title }}</h3>
              
              <div class="chapter-stats">
                <div class="stat-item">
                  <el-icon color="#909399"><Edit /></el-icon>
                  <span>{{ chapter.content_length }} 字</span>
                </div>
                <div class="stat-item">
                  <el-icon color="#409EFF"><Document /></el-icon>
                  <span>{{ chapter.version_count || 0 }} 个版本</span>
                </div>
                <div class="stat-item">
                  <el-icon color="#67C23A"><Clock /></el-icon>
                  <span>{{ new Date(chapter.created_at).toLocaleDateString() }}</span>
                </div>
              </div>
            </div>
          </div>

          <div class="chapter-actions">
            <el-button 
              type="primary" 
              @click="goToRevise(chapter.user_chapter_id)"
              :icon="MagicStick"
            >
              AI润色
            </el-button>
          </div>
        </el-card>
      </div>
      
      <el-empty 
        v-if="!loading && chapters.length === 0" 
        description="还没有上传章节"
        :image-size="200"
      >
        <el-button type="primary" size="large" @click="uploadDialogVisible = true">
          <el-icon><Upload /></el-icon>
          上传第一个章节
        </el-button>
      </el-empty>
    </div>

    <!-- 上传章节对话框 -->
    <el-dialog
      v-model="uploadDialogVisible"
      width="900px"
      :close-on-click-modal="false"
      top="5vh"
    >
      <template #header>
        <div class="dialog-header">
          <div class="dialog-title">
            <el-icon :size="24" color="#409EFF"><Upload /></el-icon>
            <span>上传章节</span>
          </div>
          <div class="word-count" v-if="uploadMode === 'text' && wordCount > 0">
            <el-icon><Edit /></el-icon>
            <span>{{ wordCount }} 字</span>
          </div>
        </div>
      </template>

      <div class="upload-mode-switch">
        <el-radio-group v-model="uploadMode" size="large">
          <el-radio-button value="text">
            <el-icon><EditPen /></el-icon>
            粘贴文本
          </el-radio-button>
          <el-radio-button value="file">
            <el-icon><FolderOpened /></el-icon>
            上传文件
          </el-radio-button>
        </el-radio-group>
      </div>

      <el-form :model="uploadForm" label-position="top" class="upload-form">
        <el-form-item label="章节标题">
          <el-input 
            v-model="uploadForm.chapterTitle" 
            placeholder="例如：第一章 觉醒"
            size="large"
          />
        </el-form-item>

        <el-form-item label="章节内容" v-if="uploadMode === 'text'">
          <el-input
            v-model="uploadForm.content"
            type="textarea"
            :rows="15"
            placeholder="粘贴你的章节内容..."
            show-word-limit
            maxlength="50000"
            class="content-textarea"
          />
        </el-form-item>

        <el-form-item label="选择文件" v-else>
          <el-upload
            :on-change="handleFileChange"
            :auto-upload="false"
            :show-file-list="true"
            :limit="1"
            accept=".txt,.doc,.docx"
            drag
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              拖拽文件到这里或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持 txt、doc、docx 格式，文件大小不超过 10MB
              </div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="uploadDialogVisible = false" size="large">
            取消
          </el-button>
          <el-button 
            type="primary" 
            @click="handleUpload" 
            :loading="uploading"
            size="large"
          >
            <el-icon v-if="!uploading"><Check /></el-icon>
            {{ uploading ? '上传中...' : '确认上传' }}
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.my-chapters-container {
  width: 100%;
  max-width: 1400px;
  margin: 0 auto;
  padding: 30px 40px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 40px;
  padding: 30px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 16px;
  color: white;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.header-text h1 {
  margin: 0;
  font-size: 28px;
  font-weight: 600;
}

.subtitle {
  margin: 5px 0 0 0;
  font-size: 14px;
  opacity: 0.9;
}

.chapters-section {
  min-height: 400px;
}

.chapters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 24px;
}

.chapter-card {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border-radius: 12px;
  overflow: hidden;
}

.chapter-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}

.chapter-card.has-versions {
  border: 2px solid #409EFF;
}

.chapter-content {
  display: flex;
  gap: 20px;
  padding: 20px;
  align-items: flex-start;
}

.chapter-icon {
  flex-shrink: 0;
  width: 70px;
  height: 70px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: white;
}

.chapter-info {
  flex: 1;
  min-width: 0;
}

.chapter-title {
  margin: 0 0 12px 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chapter-stats {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #606266;
}

.chapter-actions {
  display: flex;
  gap: 8px;
  padding: 0 20px 20px 20px;
  border-top: 1px solid #EBEEF5;
  padding-top: 16px;
}

.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dialog-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 20px;
  font-weight: 600;
}

.word-count {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: #F5F7FA;
  border-radius: 20px;
  font-size: 14px;
  color: #606266;
}

.upload-mode-switch {
  margin-bottom: 30px;
  text-align: center;
}

.upload-form {
  margin-top: 20px;
}

.content-textarea :deep(.el-textarea__inner) {
  font-size: 15px;
  line-height: 1.8;
  border-radius: 8px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

:deep(.el-upload-dragger) {
  border-radius: 8px;
  border: 2px dashed #d9d9d9;
  transition: all 0.3s;
}

:deep(.el-upload-dragger:hover) {
  border-color: #409EFF;
}
</style>