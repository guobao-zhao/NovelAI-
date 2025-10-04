<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { classicAPI } from '../api'

// 创建小说对话框
const createNovelDialogVisible = ref(false)
const novelForm = ref({
  novelName: '',
  author: ''
})
const creatingNovel = ref(false)

// 上传章节对话框
const uploadChapterDialogVisible = ref(false)
const chapterForm = ref({
  chapterTitle: '',
  content: ''
})
const uploadingChapter = ref(false)
const currentNovel = ref<any>(null)

const novels = ref<any[]>([])
const loading = ref(false)
const selectedNovel = ref<any>(null)
const chapters = ref<any[]>([])
const chapterDialogVisible = ref(false)
const selectedChapter = ref<any>(null)

// 获取小说列表
const fetchNovels = async () => {
  loading.value = true
  try {
    const data = await classicAPI.getNovels() as any
    novels.value = data
  } catch (error) {
    ElMessage.error('获取小说列表失败')
  } finally {
    loading.value = false
  }
}

// 查看章节列表
const viewChapters = async (novel: any) => {
  selectedNovel.value = novel
  try {
    const data = await classicAPI.getChapters(novel.novel_id) as any
    chapters.value = data
  } catch (error) {
    ElMessage.error('获取章节列表失败')
  }
}

// 查看章节详情
const viewChapterDetail = async (chapter: any) => {
  try {
    const data = await classicAPI.getChapterDetail(chapter.chapter_id) as any
    selectedChapter.value = data
    chapterDialogVisible.value = true
  } catch (error) {
    ElMessage.error('获取章节详情失败')
  }
}

// 创建小说
const handleCreateNovel = async () => {
  if (!novelForm.value.novelName || !novelForm.value.author) {
    ElMessage.warning('请填写小说名称和作者')
    return
  }

  creatingNovel.value = true
  try {
    await classicAPI.createNovel({
      novel_name: novelForm.value.novelName,
      author: novelForm.value.author
    })
    ElMessage.success('小说创建成功！')
    createNovelDialogVisible.value = false
    novelForm.value = { novelName: '', author: '' }
    fetchNovels()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '创建失败')
  } finally {
    creatingNovel.value = false
  }
}

// 打开上传章节对话框
const openUploadChapter = (novel: any) => {
  currentNovel.value = novel
  chapterForm.value = { chapterTitle: '', content: '' }
  uploadChapterDialogVisible.value = true
}

// 上传章节
const handleUploadChapter = async () => {
  if (!chapterForm.value.chapterTitle || !chapterForm.value.content) {
    ElMessage.warning('请填写章节标题并粘贴内容')
    return
  }

  const formData = new FormData()
  formData.append('novel_id', currentNovel.value.novel_id)
  formData.append('chapter_title', chapterForm.value.chapterTitle)
  formData.append('content', chapterForm.value.content)

  uploadingChapter.value = true
  try {
    await classicAPI.uploadChapter(formData)
    ElMessage.success('章节上传成功！AI正在分析中...')
    uploadChapterDialogVisible.value = false
    chapterForm.value = { chapterTitle: '', content: '' }
    // 刷新章节列表
    if (selectedNovel.value?.novel_id === currentNovel.value.novel_id) {
      viewChapters(currentNovel.value)
    }
    fetchNovels()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '上传失败')
  } finally {
    uploadingChapter.value = false
  }
}

onMounted(() => {
  fetchNovels()
})
</script>

<template>
  <div class="classic-container">
    <el-page-header @back="$router.back()" title="返回">
      <template #content>
        <div class="header-content">
          <el-icon :size="24"><Reading /></el-icon>
          <span>经典小说学习</span>
        </div>
      </template>
      <template #extra>
        <el-button type="primary" @click="createNovelDialogVisible = true">
          <el-icon><Plus /></el-icon>
          创建新小说
        </el-button>
      </template>
    </el-page-header>

    <!-- 小说列表 -->
    <div class="novels-section" v-loading="loading">
      <div class="novels-grid" v-if="novels.length > 0">
        <el-card 
          v-for="novel in novels" 
          :key="novel.novel_id" 
          class="novel-card" 
          shadow="hover"
        >
          <div class="novel-header">
            <el-icon :size="40" color="#409EFF"><Notebook /></el-icon>
          </div>
          <h3>{{ novel.novel_name }}</h3>
          <p class="author">作者：{{ novel.author }}</p>
          <div class="novel-meta">
            <el-tag type="success">{{ novel.chapter_count }} 章节</el-tag>
            <span class="upload-date">{{ new Date(novel.created_at).toLocaleDateString() }}</span>
          </div>
          <div class="novel-actions">
            <el-button type="primary" size="small" @click="openUploadChapter(novel)">
              <el-icon><Upload /></el-icon>
              上传章节
            </el-button>
            <el-button size="small" @click="viewChapters(novel)">
              <el-icon><View /></el-icon>
              查看章节
            </el-button>
          </div>
        </el-card>
      </div>
      
      <el-empty v-if="!loading && novels.length === 0" description="还没有创建经典小说,点击上方【创建新小说】开始吧！" />
    </div>

    <!-- 章节列表抽屉 -->
    <el-drawer
      v-model="selectedNovel"
      :title="`${selectedNovel?.novel_name} - 章节列表`"
      size="50%"
    >
      <el-space direction="vertical" fill style="width: 100%">
        <el-card v-for="chapter in chapters" :key="chapter.chapter_id" shadow="hover" class="chapter-item">
          <div class="chapter-info">
            <h4>{{ chapter.chapter_title }}</h4>
            <p class="chapter-preview">{{ chapter.content_preview }}</p>
            <div class="chapter-meta">
              <el-tag v-if="chapter.has_analysis" type="success" size="small">已分析</el-tag>
              <el-tag v-else type="info" size="small">未分析</el-tag>
              <el-button type="primary" link @click="viewChapterDetail(chapter)">查看详情</el-button>
            </div>
          </div>
        </el-card>
      </el-space>
    </el-drawer>

    <!-- 章节详情对话框 -->
    <el-dialog v-model="chapterDialogVisible" :title="selectedChapter?.chapter_title" width="80%">
      <el-tabs>
        <el-tab-pane label="章节内容">
          <div class="chapter-content">
            {{ selectedChapter?.content }}
          </div>
        </el-tab-pane>
        <el-tab-pane label="AI分析结果" v-if="selectedChapter?.analysis">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="写作风格">
              <pre>{{ JSON.stringify(selectedChapter.analysis.writing_style, null, 2) }}</pre>
            </el-descriptions-item>
            <el-descriptions-item label="写作技巧">
              <pre>{{ JSON.stringify(selectedChapter.analysis.techniques, null, 2) }}</pre>
            </el-descriptions-item>
            <el-descriptions-item label="人物刻画">
              <pre>{{ JSON.stringify(selectedChapter.analysis.character_portrayal, null, 2) }}</pre>
            </el-descriptions-item>
            <el-descriptions-item label="剧情设定">
              <pre>{{ JSON.stringify(selectedChapter.analysis.plot_design, null, 2) }}</pre>
            </el-descriptions-item>
          </el-descriptions>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>

    <!-- 创建小说对话框 -->
    <el-dialog v-model="createNovelDialogVisible" title="创建经典小说" width="600px">
      <el-form :model="novelForm" label-width="100px">
        <el-form-item label="小说名称">
          <el-input v-model="novelForm.novelName" placeholder="例如：诡秘之主" />
        </el-form-item>
        <el-form-item label="作者">
          <el-input v-model="novelForm.author" placeholder="例如：爱潜水的乌贼" />
        </el-form-item>
        <el-alert
          title="提示"
          type="info"
          :closable="false"
          style="margin-top: 10px;"
          description="创建小说后，您可以在该小说下多次上传不同章节，系统会分析所有章节来学习写作风格。"
        />
      </el-form>
      <template #footer>
        <el-button @click="createNovelDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreateNovel" :loading="creatingNovel">
          {{ creatingNovel ? '创建中...' : '创建小说' }}
        </el-button>
      </template>
    </el-dialog>

    <!-- 上传章节对话框 -->
    <el-dialog 
      v-model="uploadChapterDialogVisible" 
      :title="`上传章节 - ${currentNovel?.novel_name}`" 
      width="900px"
    >
      <el-form :model="chapterForm" label-width="100px">
        <el-form-item label="章节标题">
          <el-input v-model="chapterForm.chapterTitle" placeholder="例如：第一章 克莱恩" />
        </el-form-item>
        <el-form-item label="章节内容">
          <el-input
            v-model="chapterForm.content"
            type="textarea"
            :rows="15"
            placeholder="粘贴经典小说的章节内容...&#10;&#10;💡 提示：&#10;- 从txt文件中复制一个完整章节&#10;- 建议每个章节2000-5000字&#10;- 可以多次上传不同章节&#10;- AI会分析所有章节学习写作风格"
            show-word-limit
            maxlength="50000"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="uploadChapterDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleUploadChapter" :loading="uploadingChapter">
          {{ uploadingChapter ? 'AI分析中...' : '上传并分析' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.classic-container {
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

.novels-section {
  margin-top: 40px;
}

.novels-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 30px;
}

.novel-card {
  transition: all 0.3s;
  text-align: center;
  margin-bottom: 30px;
  min-height: 380px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 35px 25px;
  border-radius: 12px;
}

.novel-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 16px 32px rgba(0, 0, 0, 0.2);
  cursor: pointer;
}

.novel-header {
  margin-bottom: 25px;
}

.novel-header .el-icon {
  font-size: 48px;
}

.novel-card h3 {
  font-size: 22px;
  margin-bottom: 12px;
  color: #333;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.author {
  color: #666;
  margin-bottom: 20px;
  font-size: 15px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.novel-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.upload-date {
  color: #999;
  font-size: 12px;
}

.novel-actions {
  margin-top: 20px;
  display: flex;
  gap: 12px;
  justify-content: center;
}

.novel-actions .el-button {
  font-size: 14px;
}

.chapter-item {
  margin-bottom: 10px;
  cursor: pointer;
}

.chapter-info h4 {
  margin-bottom: 10px;
  color: #333;
}

.chapter-preview {
  color: #666;
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 10px;
}

.chapter-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chapter-content {
  max-height: 500px;
  overflow-y: auto;
  line-height: 2;
  white-space: pre-wrap;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}

pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  background: #f5f7fa;
  padding: 10px;
  border-radius: 4px;
}
</style>

