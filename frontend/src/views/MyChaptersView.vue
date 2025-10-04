<script setup lang="ts">
import { ref, onMounted } from 'vue'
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
    <el-page-header @back="$router.back()" title="返回">
      <template #content>
        <div class="header-content">
          <el-icon :size="24"><Document /></el-icon>
          <span>我的章节</span>
        </div>
      </template>
      <template #extra>
        <el-button type="primary" @click="uploadDialogVisible = true">
          <el-icon><Plus /></el-icon>
          上传新章节
        </el-button>
      </template>
    </el-page-header>

    <!-- 章节列表 -->
    <div class="chapters-section" v-loading="loading">
      <div class="chapters-grid" v-if="chapters.length > 0">
        <el-card 
          v-for="chapter in chapters" 
          :key="chapter.user_chapter_id" 
          class="chapter-card" 
          shadow="hover"
        >
          <div class="chapter-header">
            <h3>{{ chapter.chapter_title }}</h3>
            <el-tag v-if="chapter.version_count > 0" type="success">
              {{ chapter.version_count }} 个改造版本
            </el-tag>
            <el-tag v-else type="info">未改造</el-tag>
          </div>
          <p class="chapter-preview">{{ chapter.content_preview }}</p>
          <div class="chapter-footer">
            <span class="create-date">{{ new Date(chapter.created_at).toLocaleDateString() }}</span>
            <el-button type="primary" @click="goToRevise(chapter.user_chapter_id)">
              {{ chapter.version_count > 0 ? '查看改造' : '开始改造' }}
              <el-icon><ArrowRight /></el-icon>
            </el-button>
          </div>
        </el-card>
      </div>
      
      <el-empty v-if="!loading && chapters.length === 0" description="还没有上传章节，快去上传吧！" />
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传新章节" width="900px">
      <el-radio-group v-model="uploadMode" style="margin-bottom: 20px;">
        <el-radio-button value="text">直接粘贴</el-radio-button>
        <el-radio-button value="file">上传文件</el-radio-button>
      </el-radio-group>

      <el-form :model="uploadForm" label-width="100px">
        <el-form-item label="章节标题">
          <el-input v-model="uploadForm.chapterTitle" placeholder="输入章节标题" />
        </el-form-item>
        
        <el-form-item label="章节内容" v-if="uploadMode === 'text'">
          <el-input
            v-model="uploadForm.content"
            type="textarea"
            :rows="15"
            placeholder="粘贴或输入你的章节内容..."
          />
        </el-form-item>
        
        <el-form-item label="章节文件" v-if="uploadMode === 'file'">
          <el-upload
            :auto-upload="false"
            :on-change="handleFileChange"
            :limit="1"
            accept=".txt,.docx,.pdf"
          >
            <el-button type="primary">选择文件</el-button>
            <template #tip>
              <div class="el-upload__tip">支持 txt、docx、pdf 格式</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleUpload" :loading="uploading">
          {{ uploading ? '上传中...' : '上传' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.my-chapters-container {
  width: 100%;
  padding: 0 60px;
  box-sizing: border-box;
}

.header-content {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 18px;
  font-weight: 600;
}

.chapters-section {
  margin-top: 40px;
}

.chapters-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 30px;
}

.chapter-card {
  margin-bottom: 30px;
  min-height: 320px;
  display: flex;
  flex-direction: column;
  transition: all 0.3s;
  padding: 28px;
  border-radius: 12px;
}

.chapter-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 16px 32px rgba(0, 0, 0, 0.2);
  cursor: pointer;
}

.chapter-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
  gap: 10px;
}

.chapter-header h3 {
  font-size: 18px;
  color: #333;
  margin: 0;
  flex: 1;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  line-height: 1.5;
}

.chapter-preview {
  color: #666;
  line-height: 1.8;
  margin-bottom: 20px;
  min-height: 90px;
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
}

.chapter-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: auto;
  padding-top: 15px;
  border-top: 1px solid #eee;
}

.create-date {
  color: #999;
  font-size: 12px;
}
</style>

