<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { classicAPI } from '../api'

// 创建小说对话框
const createNovelDialogVisible = ref(false)
const novelForm = ref({
  novelName: '',
  author: ''
})
const creatingNovel = ref(false)

// 分析章节对话框
const analyzeChapterDialogVisible = ref(false)
const chapterContent = ref('')
const analyzingChapter = ref(false)
const currentNovel = ref<any>(null)

// 查看纲领对话框
const guidelinesDialogVisible = ref(false)
const selectedNovel = ref<any>(null)
const guidelines = ref<any>(null)
const loadingGuidelines = ref(false)

const novels = ref<any[]>([])
const loading = ref(false)

// 计算字数
const wordCount = computed(() => chapterContent.value.length)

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

// 创建小说
const handleCreateNovel = async () => {
  if (!novelForm.value.novelName || !novelForm.value.author) {
    ElMessage.warning('请填写完整信息')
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
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    creatingNovel.value = false
  }
}

// 打开分析章节对话框
const openAnalyzeChapter = (novel: any) => {
  currentNovel.value = novel
  chapterContent.value = ''
  analyzeChapterDialogVisible.value = true
}

// 分析章节
const handleAnalyzeChapter = async () => {
  if (!chapterContent.value.trim()) {
    ElMessage.warning('请粘贴章节内容')
    return
  }
  
  if (chapterContent.value.length < 500) {
    ElMessage.warning('章节内容太短，建议至少500字以上')
    return
  }
  
  analyzingChapter.value = true
  try {
    const result = await classicAPI.analyzeChapter(
      currentNovel.value.novel_id,
      chapterContent.value
    ) as any
    
    ElMessage.success({
      message: `✅ 分析完成！已分析 ${result.chapters_analyzed} 个章节`,
      duration: 3000
    })
    analyzeChapterDialogVisible.value = false
    chapterContent.value = ''
    fetchNovels()
    
    // 自动打开查看纲领
    setTimeout(() => {
      viewGuidelines(currentNovel.value)
    }, 500)
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '分析失败')
  } finally {
    analyzingChapter.value = false
  }
}

// 查看写作纲领
const viewGuidelines = async (novel: any) => {
  if (!novel.has_guidelines) {
    ElMessage.warning('该小说还没有分析章节，请先上传章节进行分析')
    return
  }
  
  selectedNovel.value = novel
  guidelinesDialogVisible.value = true
  loadingGuidelines.value = true
  
  try {
    const data = await classicAPI.getGuidelines(novel.novel_id) as any
    guidelines.value = data.writing_guidelines
  } catch (error) {
    ElMessage.error('获取写作纲领失败')
  } finally {
    loadingGuidelines.value = false
  }
}

// 删除小说
const deleteNovel = async (novel: any) => {
  ElMessageBox.confirm(
    `确定要删除《${novel.novel_name}》吗？删除后写作纲领将无法恢复。`,
    '确认删除',
    {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
      confirmButtonClass: 'el-button--danger'
    }
  ).then(async () => {
    try {
      await classicAPI.deleteNovel(novel.novel_id)
      ElMessage.success('删除成功')
      fetchNovels()
    } catch (error) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {})
}

onMounted(() => {
  fetchNovels()
})
</script>

<template>
  <div class="classic-container">
    <div class="page-header">
      <div class="header-left">
        <el-icon :size="32" color="#409EFF"><Reading /></el-icon>
        <div class="header-text">
          <h1>经典小说学习</h1>
          <p class="subtitle">通过分析经典作品，提炼作家级写作纲领</p>
        </div>
      </div>
      <el-button type="primary" size="large" @click="createNovelDialogVisible = true">
        <el-icon><Plus /></el-icon>
        创建小说
      </el-button>
    </div>

    <!-- 小说列表 -->
    <div class="novels-section" v-loading="loading">
      <div class="novels-grid" v-if="novels.length > 0">
        <el-card 
          v-for="novel in novels" 
          :key="novel.novel_id" 
          class="novel-card" 
          :class="{ 'has-guidelines': novel.has_guidelines }"
          shadow="hover"
        >
          <div class="novel-content">
            <div class="novel-icon">
              <el-icon :size="50"><Notebook /></el-icon>
            </div>
            
            <div class="novel-info">
              <h3 class="novel-title">{{ novel.novel_name }}</h3>
              <p class="novel-author">{{ novel.author }}</p>
              
              <div class="novel-stats">
                <div class="stat-item">
                  <el-icon color="#67C23A"><Document /></el-icon>
                  <span>{{ novel.chapters_analyzed || 0 }} 章节</span>
                </div>
                <div class="stat-item" v-if="novel.has_guidelines">
                  <el-icon color="#409EFF"><CircleCheck /></el-icon>
                  <span>已生成纲领</span>
                </div>
                <div class="stat-item" v-else>
                  <el-icon color="#909399"><Clock /></el-icon>
                  <span>待分析</span>
                </div>
              </div>
            </div>
          </div>

          <div class="novel-actions">
            <el-button 
              type="primary" 
              @click="openAnalyzeChapter(novel)"
              :icon="Upload"
            >
              分析章节
            </el-button>
            <el-button 
              @click="viewGuidelines(novel)"
              :disabled="!novel.has_guidelines"
              :icon="View"
            >
              查看纲领
            </el-button>
            <el-button 
              type="danger"
              text
              @click="deleteNovel(novel)"
              :icon="Delete"
            >
            </el-button>
          </div>
        </el-card>
      </div>
      
      <el-empty 
        v-if="!loading && novels.length === 0" 
        description="还没有创建经典小说"
        :image-size="200"
      >
        <el-button type="primary" size="large" @click="createNovelDialogVisible = true">
          <el-icon><Plus /></el-icon>
          创建第一部小说
        </el-button>
      </el-empty>
    </div>

    <!-- 创建小说对话框 -->
    <el-dialog
      v-model="createNovelDialogVisible"
      title="创建经典小说"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form :model="novelForm" label-position="top">
        <el-form-item label="小说名称">
          <el-input 
            v-model="novelForm.novelName" 
            placeholder="例如：诡秘之主"
            size="large"
          />
        </el-form-item>
        <el-form-item label="作者">
          <el-input 
            v-model="novelForm.author" 
            placeholder="例如：爱潜水的乌贼"
            size="large"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createNovelDialogVisible = false" size="large">取消</el-button>
        <el-button 
          type="primary" 
          @click="handleCreateNovel" 
          :loading="creatingNovel"
          size="large"
        >
          创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 分析章节对话框 -->
    <el-dialog
      v-model="analyzeChapterDialogVisible"
      width="900px"
      :close-on-click-modal="false"
      top="5vh"
    >
      <template #header>
        <div class="dialog-header">
          <div class="dialog-title">
            <el-icon :size="24" color="#409EFF"><MagicStick /></el-icon>
            <span>分析《{{ currentNovel?.novel_name }}》</span>
          </div>
          <div class="word-count" :class="{ 'valid': wordCount >= 500 }">
            <el-icon><Edit /></el-icon>
            <span>{{ wordCount }} 字</span>
          </div>
        </div>
      </template>
      
      <el-alert 
        type="info" 
        :closable="false"
        class="tips-alert"
      >
        <template #title>
          <div class="tips-content">
            <div class="tip-item">💡 粘贴完整章节内容，AI 会自动提取写作技巧</div>
            <div class="tip-item">🔄 相同技巧会智能去重，只保留独特内容</div>
            <div class="tip-item">🗑️ 章节内容不会保存，仅保存提炼的纲领</div>
          </div>
        </template>
      </el-alert>
      
      <div class="content-input-area">
        <el-input
          v-model="chapterContent"
          type="textarea"
          :rows="18"
          placeholder="将经典小说的章节内容粘贴到这里...&#10;&#10;建议每次粘贴 2000-5000 字的完整章节，内容越丰富，提取的写作技巧越全面。"
          show-word-limit
          maxlength="50000"
          class="content-textarea"
        />
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="analyzeChapterDialogVisible = false" size="large">
            取消
          </el-button>
          <el-button 
            type="primary" 
            @click="handleAnalyzeChapter" 
            :loading="analyzingChapter"
            :disabled="wordCount < 500"
            size="large"
          >
            <el-icon v-if="!analyzingChapter"><MagicStick /></el-icon>
            {{ analyzingChapter ? 'AI 分析中，请稍候...' : '开始分析' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 查看写作纲领对话框 -->
    <el-dialog
      v-model="guidelinesDialogVisible"
      width="85%"
      top="5vh"
      :close-on-click-modal="false"
    >
      <template #header>
        <div class="guidelines-header">
          <div class="guidelines-title">
            <el-icon :size="28" color="#409EFF"><Notebook /></el-icon>
            <div>
              <h2>《{{ selectedNovel?.novel_name }}》写作纲领</h2>
              <p class="guidelines-subtitle">作者：{{ selectedNovel?.author }} · 已分析 {{ selectedNovel?.chapters_analyzed }} 个章节</p>
            </div>
          </div>
        </div>
      </template>

      <div v-loading="loadingGuidelines" class="guidelines-content">
        <div v-if="guidelines" class="guidelines-sections">
          <!-- 核心风格 -->
          <div class="guideline-section" v-if="guidelines.core_style">
            <div class="section-header">
              <el-icon :size="24" color="#409EFF"><EditPen /></el-icon>
              <h3>核心写作风格</h3>
            </div>
            <el-card class="guideline-card">
              <div class="guideline-grid">
                <div class="guideline-item" v-for="(value, key) in guidelines.core_style" :key="key">
                  <div class="item-label">{{ formatKey(key) }}</div>
                  <div class="item-value">{{ value }}</div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 关键技巧 -->
          <div class="guideline-section" v-if="guidelines.key_techniques">
            <div class="section-header">
              <el-icon :size="24" color="#67C23A"><Star /></el-icon>
              <h3>关键写作技巧</h3>
            </div>
            <el-card class="guideline-card">
              <div class="guideline-grid">
                <div class="guideline-item" v-for="(value, key) in guidelines.key_techniques" :key="key">
                  <div class="item-label">{{ formatKey(key) }}</div>
                  <div class="item-value">{{ value }}</div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 人物刻画 -->
          <div class="guideline-section" v-if="guidelines.character_methods">
            <div class="section-header">
              <el-icon :size="24" color="#E6A23C"><UserFilled /></el-icon>
              <h3>人物刻画要领</h3>
            </div>
            <el-card class="guideline-card">
              <div class="guideline-grid">
                <div class="guideline-item" v-for="(value, key) in guidelines.character_methods" :key="key">
                  <div class="item-label">{{ formatKey(key) }}</div>
                  <div class="item-value">{{ value }}</div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 剧情设计 -->
          <div class="guideline-section" v-if="guidelines.plot_principles">
            <div class="section-header">
              <el-icon :size="24" color="#F56C6C"><TrendCharts /></el-icon>
              <h3>剧情设计原则</h3>
            </div>
            <el-card class="guideline-card">
              <div class="guideline-grid">
                <div class="guideline-item" v-for="(value, key) in guidelines.plot_principles" :key="key">
                  <div class="item-label">{{ formatKey(key) }}</div>
                  <div class="item-value">{{ value }}</div>
                </div>
              </div>
            </el-card>
          </div>

          <!-- 实用建议 -->
          <div class="guideline-section" v-if="guidelines.practical_tips">
            <div class="section-header">
              <el-icon :size="24" color="#909399"><Opportunity /></el-icon>
              <h3>实用写作建议</h3>
            </div>
            <el-card class="guideline-card">
              <div class="guideline-grid">
                <div class="guideline-item" v-for="(value, key) in guidelines.practical_tips" :key="key">
                  <div class="item-label">{{ formatKey(key) }}</div>
                  <div class="item-value">{{ value }}</div>
                </div>
              </div>
            </el-card>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script lang="ts">
// 格式化字段名
const formatKey = (key: string) => {
  const keyMap: Record<string, string> = {
    'narrative_style': '叙事风格',
    'language_features': '语言特色',
    'rhetoric_patterns': '修辞手法',
    'scene_writing': '场景描写',
    'dialogue_design': '对话设计',
    'emotion_rendering': '情感渲染',
    'personality_shaping': '性格塑造',
    'psychology_description': '心理描写',
    'behavior_logic': '行为逻辑',
    'conflict_setting': '冲突设置',
    'pacing_control': '节奏控制',
    'foreshadowing': '伏笔布局',
    'opening': '开篇技巧',
    'transition': '承转技巧',
    'ending': '结尾技巧',
    'common_issues': '常见问题'
  }
  return keyMap[key] || key
}
</script>

<style scoped>
.classic-container {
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

.novels-section {
  min-height: 400px;
}

.novels-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 24px;
}

.novel-card {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border-radius: 12px;
  overflow: hidden;
}

.novel-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}

.novel-card.has-guidelines {
  border: 2px solid #67C23A;
}

.novel-content {
  display: flex;
  gap: 20px;
  padding: 20px;
  align-items: flex-start;
}

.novel-icon {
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

.novel-info {
  flex: 1;
  min-width: 0;
}

.novel-title {
  margin: 0 0 8px 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.novel-author {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #909399;
}

.novel-stats {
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

.novel-actions {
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
  color: #909399;
}

.word-count.valid {
  background: #E1F3D8;
  color: #67C23A;
}

.tips-alert {
  margin-bottom: 20px;
  border-radius: 8px;
}

.tips-content {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tip-item {
  font-size: 14px;
  line-height: 1.6;
}

.content-input-area {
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

.guidelines-header {
  padding-bottom: 20px;
  border-bottom: 2px solid #EBEEF5;
}

.guidelines-title {
  display: flex;
  align-items: center;
  gap: 16px;
}

.guidelines-title h2 {
  margin: 0 0 4px 0;
  font-size: 24px;
  color: #303133;
}

.guidelines-subtitle {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.guidelines-content {
  min-height: 500px;
}

.guidelines-sections {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.guideline-section {
  animation: fadeInUp 0.5s ease-out;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.section-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.guideline-card {
  border-radius: 12px;
  background: #FAFAFA;
}

.guideline-grid {
  display: grid;
  gap: 20px;
}

.guideline-item {
  padding: 20px;
  background: white;
  border-radius: 8px;
  border-left: 4px solid #409EFF;
  transition: all 0.3s;
}

.guideline-item:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  transform: translateX(4px);
}

.item-label {
  font-size: 14px;
  font-weight: 600;
  color: #409EFF;
  margin-bottom: 8px;
}

.item-value {
  font-size: 15px;
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
}
</style>
