<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userChapterAPI, classicAPI, outlineAPI } from '../api'

const route = useRoute()
const router = useRouter()

const chapterId = computed(() => parseInt(route.params.id as string))

const chapterDetail = ref<any>(null)
const loading = ref(false)
const revising = ref(false)
const selectedNovelId = ref<number>()
const selectedOutlineId = ref<number>()
const useOutline = ref(false)  // 是否使用大纲
const useGuidelines = ref(true)  // 是否使用写作纲领（默认启用）
const novels = ref<any[]>([])
const outlines = ref<any[]>([])

const compareMode = ref(false)
const selectedVersion = ref<any>(null)

// 获取章节详情
const fetchChapterDetail = async () => {
  loading.value = true
  try {
    const data = await userChapterAPI.getDetail(chapterId.value) as any
    chapterDetail.value = data
    if (data.versions && data.versions.length > 0) {
      selectedVersion.value = data.versions[0]
    }
  } catch (error) {
    ElMessage.error('获取章节详情失败')
  } finally {
    loading.value = false
  }
}

// 获取经典小说列表
const fetchNovels = async () => {
  try {
    const data = await classicAPI.getNovels() as any
    novels.value = data
  } catch (error) {
    console.error('获取小说列表失败')
  }
}

// 获取大纲列表
const fetchOutlines = async () => {
  try {
    const data = await outlineAPI.getList() as any
    outlines.value = data.outlines || []
  } catch (error) {
    console.error('获取大纲列表失败')
  }
}

// 开始改造（基于原文）
const startRevise = async () => {
  ElMessageBox.confirm(
    '确认要开始AI改造吗？这可能需要几十秒时间。',
    '确认改造',
    {
      confirmButtonText: '开始改造',
      cancelButtonText: '取消',
      type: 'warning',
    }
  ).then(async () => {
    revising.value = true
    try {
      const result = await userChapterAPI.reviseChapter(
        chapterId.value,
        selectedNovelId.value,
        useOutline.value ? selectedOutlineId.value : undefined,  // 只有勾选时才传入大纲ID
        undefined,  // sourceContent
        useGuidelines.value  // 传入写作纲领选项
      ) as any
      
      ElMessage.success('改造成功！')
      await fetchChapterDetail()
      selectedVersion.value = chapterDetail.value.versions[0]
      compareMode.value = true
    } catch (error: any) {
      ElMessage.error(error.response?.data?.detail || '改造失败')
    } finally {
      revising.value = false
    }
  }).catch(() => {})
}

// 再次改造（基于已改造的内容）
const reviseAgain = async () => {
  if (!selectedVersion.value) {
    ElMessage.warning('请先选择一个改造版本')
    return
  }
  
  ElMessageBox.confirm(
    '将基于当前选中的改造版本进行再次优化，确认继续吗？',
    '再次改造',
    {
      confirmButtonText: '开始改造',
      cancelButtonText: '取消',
      type: 'warning',
    }
  ).then(async () => {
    revising.value = true
    try {
      const result = await userChapterAPI.reviseChapter(
        chapterId.value,
        selectedNovelId.value,
        useOutline.value ? selectedOutlineId.value : undefined,  // 只有勾选时才传入大纲ID
        selectedVersion.value.revised_content,  // 传入已改造的内容
        useGuidelines.value  // 传入写作纲领选项
      ) as any
      
      ElMessage.success('再次改造成功！')
      await fetchChapterDetail()
      selectedVersion.value = chapterDetail.value.versions[0]
      compareMode.value = true
    } catch (error: any) {
      ElMessage.error(error.response?.data?.detail || '再次改造失败')
    } finally {
      revising.value = false
    }
  }).catch(() => {})
}

// 发布版本
const publishVersion = async (versionId: number) => {
  ElMessageBox.prompt('请输入发布平台链接（选填）', '发布章节', {
    confirmButtonText: '确认发布',
    cancelButtonText: '取消',
    inputPattern: /.*/,
  }).then(async ({ value }) => {
    try {
      await userChapterAPI.publishVersion(versionId, value)
      ElMessage.success('发布成功！')
      fetchChapterDetail()
    } catch (error) {
      ElMessage.error('发布失败')
    }
  }).catch(() => {})
}

// 文本差异高亮（简单版本）
const getDiffHtml = (original: string, revised: string) => {
  // 这里只是简单处理，实际项目可以使用 diff 库
  return {
    original: original,
    revised: revised
  }
}

// 复制改造后的内容
const copyRevisedContent = async () => {
  if (!selectedVersion.value) {
    ElMessage.warning('请先选择一个改造版本')
    return
  }
  
  try {
    // 使用 Clipboard API 复制内容，保持段落格式
    await navigator.clipboard.writeText(selectedVersion.value.revised_content)
    ElMessage.success('复制成功！已保留段落格式')
  } catch (error) {
    // 如果 Clipboard API 失败，使用传统方法
    const textarea = document.createElement('textarea')
    textarea.value = selectedVersion.value.revised_content
    textarea.style.position = 'fixed'
    textarea.style.opacity = '0'
    document.body.appendChild(textarea)
    textarea.select()
    
    try {
      document.execCommand('copy')
      ElMessage.success('复制成功！已保留段落格式')
    } catch (err) {
      ElMessage.error('复制失败，请手动复制')
    }
    
    document.body.removeChild(textarea)
  }
}

onMounted(() => {
  fetchChapterDetail()
  fetchNovels()
  fetchOutlines()
})
</script>

<template>
  <div class="revise-container" v-loading="loading">
    <el-page-header @back="router.back()" title="返回">
      <template #content>
        <div class="header-content">
          <el-icon :size="24"><Edit /></el-icon>
          <span>{{ chapterDetail?.chapter_title }}</span>
        </div>
      </template>
      <template #extra>
        <el-space>
          <el-switch
            v-model="compareMode"
            active-text="对比模式"
            inactive-text="单独显示"
            v-if="selectedVersion"
          />
          <el-button 
            type="primary" 
            @click="startRevise" 
            :loading="revising"
            v-if="chapterDetail"
          >
            <el-icon><MagicStick /></el-icon>
            {{ revising ? 'AI改造中...' : '开始AI改造' }}
          </el-button>
        </el-space>
      </template>
    </el-page-header>

    <div class="content-section" v-if="chapterDetail">
      <!-- 版本选择与操作 -->
      <el-card class="versions-card">
        <template #header>
          <div class="card-header-row">
            <h3 style="margin: 0;">
              {{ chapterDetail.versions && chapterDetail.versions.length > 0 ? '改造版本' : '开始改造' }}
            </h3>
            <div class="header-actions">
              <!-- 经典小说选择 -->
              <el-select 
                v-model="selectedNovelId" 
                placeholder="选择经典小说风格" 
                style="width: 250px; margin-right: 15px;"
                size="small"
                clearable
              >
                <el-option
                  v-for="novel in novels"
                  :key="novel.novel_id"
                  :label="`${novel.novel_name}（${novel.author}）`"
                  :value="novel.novel_id"
                >
                  <span>{{ novel.novel_name }}</span>
                  <el-tag v-if="novel.has_guidelines" type="success" size="small" style="margin-left: 8px;">
                    已生成纲领
                  </el-tag>
                  <el-tag v-if="novel.chapters_analyzed > 0" type="warning" size="small" style="margin-left: 4px;">
                    {{ novel.chapters_analyzed }}章
                  </el-tag>
                </el-option>
              </el-select>
              
              <!-- 写作纲领选项 -->
              <el-tooltip 
                content="使用作家级写作纲领进行改造，效果更专业！（需要先上传并分析经典小说章节）" 
                placement="top"
                v-if="selectedNovelId"
              >
                <el-checkbox 
                  v-model="useGuidelines" 
                  :disabled="!novels.find(n => n.novel_id === selectedNovelId)?.has_guidelines"
                  style="margin-right: 15px;"
                >
                  使用写作纲领
                  <el-tag 
                    v-if="useGuidelines && novels.find(n => n.novel_id === selectedNovelId)?.has_guidelines" 
                    type="success" 
                    size="small"
                  >
                    作家级
                  </el-tag>
                </el-checkbox>
              </el-tooltip>
              
              <!-- 大纲参考勾选 -->
              <el-tooltip content="勾选后AI会参考大纲设定进行改造，避免战力失控" placement="top">
                <el-checkbox v-model="useOutline" :disabled="outlines.length === 0">
                  参考大纲
                  <el-tag size="small" type="info" v-if="selectedOutlineId && useOutline">
                    {{ outlines.find(o => o.outline_id === selectedOutlineId)?.novel_title }}
                  </el-tag>
                </el-checkbox>
              </el-tooltip>
              
              <!-- 大纲选择（仅在勾选时显示） -->
              <el-select 
                v-if="useOutline && outlines.length > 0" 
                v-model="selectedOutlineId" 
                placeholder="选择大纲" 
                style="width: 200px; margin-left: 10px;"
                size="small"
              >
                <el-option
                  v-for="outline in outlines"
                  :key="outline.outline_id"
                  :label="outline.novel_title"
                  :value="outline.outline_id"
                />
              </el-select>
            </div>
          </div>
        </template>
        
        <!-- 版本列表 -->
        <div v-if="chapterDetail.versions && chapterDetail.versions.length > 0">
          <el-radio-group v-model="selectedVersion" class="version-list">
            <el-radio 
              v-for="version in chapterDetail.versions" 
              :key="version.version_id"
              :value="version"
              class="version-item"
            >
              <div class="version-info">
                <span class="version-title">版本 {{ chapterDetail.versions.length - chapterDetail.versions.indexOf(version) }}</span>
                <el-tag size="small" type="success">{{ version.style_reference }}</el-tag>
                <el-tag size="small" v-if="version.is_published" type="warning">已发布</el-tag>
                <span class="version-date">{{ new Date(version.created_at).toLocaleString() }}</span>
              </div>
            </el-radio>
          </el-radio-group>
          
          <!-- 操作按钮组 -->
          <div class="action-buttons">
            <el-button 
              type="primary" 
              @click="reviseAgain" 
              :loading="revising"
            >
              <el-icon><Refresh /></el-icon>
              {{ revising ? 'AI改造中...' : 'AI改造（基于选中版本）' }}
            </el-button>
            <el-button 
              v-if="selectedVersion && !selectedVersion.is_published"
              type="success" 
              @click="publishVersion(selectedVersion.version_id)"
            >
              <el-icon><Upload /></el-icon>
              发布此版本
            </el-button>
          </div>
        </div>
        
        <!-- 首次改造提示 -->
        <div v-else class="first-revise-hint">
          <el-empty description="还没有改造版本">
            <el-button 
              type="primary" 
              size="large"
              @click="startRevise" 
              :loading="revising"
            >
              <el-icon><MagicStick /></el-icon>
              {{ revising ? 'AI改造中...' : '开始AI改造' }}
            </el-button>
          </el-empty>
        </div>
      </el-card>

      <!-- 内容展示 -->
      <div v-if="compareMode && selectedVersion" class="compare-view">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>原文</span>
                  <el-tag type="info">{{ chapterDetail.original_content.length }} 字</el-tag>
                </div>
              </template>
              <div class="content-display">
                {{ chapterDetail.original_content }}
              </div>
            </el-card>
          </el-col>
          <el-col :span="12">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>改造后</span>
                  <el-space>
                    <el-tag type="success">{{ selectedVersion.revised_content.length }} 字</el-tag>
                    <el-button 
                      type="primary" 
                      size="small" 
                      @click="copyRevisedContent"
                      :icon="DocumentCopy"
                    >
                      复制改造内容
                    </el-button>
                  </el-space>
                </div>
              </template>
              <div class="content-display revised">
                {{ selectedVersion.revised_content }}
              </div>
            </el-card>
          </el-col>
        </el-row>
      </div>

      <div v-else-if="selectedVersion" class="single-view">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>改造后的章节</span>
              <el-space>
                <el-tag type="success">{{ selectedVersion.style_reference }}</el-tag>
                <el-button 
                  type="primary" 
                  size="small" 
                  @click="copyRevisedContent"
                  :icon="DocumentCopy"
                >
                  复制改造内容
                </el-button>
              </el-space>
            </div>
          </template>
          <div class="content-display">
            {{ selectedVersion.revised_content }}
          </div>
        </el-card>
      </div>

      <div v-else class="single-view">
        <el-card>
          <template #header>
            <span>原始章节</span>
          </template>
          <div class="content-display">
            {{ chapterDetail.original_content }}
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped>
.revise-container {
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

.content-section {
  margin-top: 30px;
}

.settings-card,
.versions-card {
  margin-bottom: 20px;
}

.settings-card h3,
.versions-card h3 {
  margin: 0 0 20px 0;
  font-size: 18px;
  color: #333;
}

.version-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: 100%;
}

.version-item {
  width: 100%;
  padding: 10px;
  border: 1px solid #eee;
  border-radius: 8px;
  transition: all 0.3s;
}

.version-item:hover {
  background: #f5f7fa;
}

.version-info {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
}

.version-title {
  font-weight: 600;
  color: #333;
}

.version-date {
  margin-left: auto;
  color: #999;
  font-size: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.action-buttons {
  display: flex;
  gap: 10px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #eee;
}

.first-revise-hint {
  padding: 40px 0;
}

.content-display {
  line-height: 2;
  white-space: pre-wrap;
  word-wrap: break-word;
  max-height: 600px;
  overflow-y: auto;
  padding: 20px;
  background: #fafafa;
  border-radius: 8px;
  color: #333;
}

.content-display.revised {
  background: #f0f9ff;
}

.compare-view,
.single-view {
  margin-top: 20px;
}
</style>

