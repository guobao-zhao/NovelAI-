<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userChapterAPI, classicAPI, outlineAPI } from '../api'
import TextDiffViewer from '../components/TextDiffViewer.vue'

const route = useRoute()
const router = useRouter()

const chapterId = computed(() => parseInt(route.params.id as string))

const chapterDetail = ref<any>(null)
const loading = ref(false)
const revising = ref(false)
const saving = ref(false)
const selectedNovelId = ref<number>()
const selectedOutlineId = ref<number>()
const useOutline = ref(false)
const useGuidelines = ref(true)
const userSuggestions = ref('')
const novels = ref<any[]>([])
const outlines = ref<any[]>([])

const compareMode = ref(false)
const diffMode = ref(false)  // 差异对比模式
const selectedVersion = ref<any>(null)
const isEditing = ref(false)
const editedContent = ref('')

// 润色进度提示
const revisingProgress = ref('')

// 计算字数
const originalWordCount = computed(() => {
  return chapterDetail.value?.original_content?.length || 0
})

const revisedWordCount = computed(() => {
  if (isEditing.value) {
    return editedContent.value.length
  }
  return selectedVersion.value?.revised_content?.length || 0
})

// 计算字数变化
const wordCountDiff = computed(() => {
  if (!selectedVersion.value) return 0
  const diff = revisedWordCount.value - originalWordCount.value
  return diff
})

// 监听选中版本变化
watch(selectedVersion, (newVersion) => {
  if (newVersion) {
    editedContent.value = newVersion.revised_content
    isEditing.value = false
  }
})

// 获取章节详情
const fetchChapterDetail = async () => {
  loading.value = true
  try {
    const data = await userChapterAPI.getDetail(chapterId.value) as any
    chapterDetail.value = data
    if (data.versions && data.versions.length > 0) {
      selectedVersion.value = data.versions[0]
      editedContent.value = data.versions[0].revised_content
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

// 统一的改造处理函数
const handleRevise = async () => {
  const hasVersions = chapterDetail.value?.versions?.length > 0
  const isReRevise = hasVersions && selectedVersion.value
  
  // 构建确认消息
  let confirmMsg = isReRevise 
    ? '将基于当前版本进行再次优化，确认继续吗？\n\n'
    : '确认要开始AI改造吗？这可能需要几十秒时间。\n\n'
  
  if (isReRevise && isEditing.value) {
    confirmMsg += '⚠️ 将使用您编辑后的内容进行改造\n'
  }
  if (selectedNovelId.value) {
    const novel = novels.value.find(n => n.novel_id === selectedNovelId.value)
    confirmMsg += `📚 参考风格：${novel?.novel_name}\n`
  }
  if (userSuggestions.value.trim()) {
    confirmMsg += `✍️ 您的要求：${userSuggestions.value.substring(0, 50)}${userSuggestions.value.length > 50 ? '...' : ''}\n`
  }
  
  ElMessageBox.confirm(confirmMsg, isReRevise ? '再次改造' : '确认改造', {
    confirmButtonText: '开始改造',
    cancelButtonText: '取消',
    type: 'info',
    distinguishCancelAndClose: true
  }).then(async () => {
    revising.value = true
    revisingProgress.value = isReRevise ? '正在分析当前版本...' : '正在分析章节内容...'
    
    try {
      // 模拟进度更新
      setTimeout(() => { revisingProgress.value = '正在应用写作风格...' }, 3000)
      setTimeout(() => { revisingProgress.value = '正在优化文字表达...' }, 8000)
      if (!isReRevise) {
        setTimeout(() => { revisingProgress.value = '正在生成最终版本...' }, 15000)
      }
      
      // 确定要改造的内容
      let sourceContent = undefined
      let baseContent = chapterDetail.value.original_content
      
      if (isReRevise) {
        sourceContent = isEditing.value ? editedContent.value : selectedVersion.value.revised_content
        baseContent = sourceContent
      }
      
      const result = await userChapterAPI.reviseChapter(
        chapterId.value,
        selectedNovelId.value,
        useOutline.value ? selectedOutlineId.value : undefined,
        sourceContent,
        useGuidelines.value,
        userSuggestions.value || undefined
      ) as any
      
      revisingProgress.value = ''
      
      // 显示改造结果
      const wordDiff = result.revised_content.length - baseContent.length
      const diffText = wordDiff > 0 ? `增加了 ${wordDiff} 字` : wordDiff < 0 ? `精简了 ${Math.abs(wordDiff)} 字` : '字数未变'
      
      ElMessage.success({
        message: `✅ 改造成功！${diffText}`,
        duration: 3000,
        showClose: true
      })
      
      await fetchChapterDetail()
      selectedVersion.value = chapterDetail.value.versions[0]
      compareMode.value = true  // 改造成功后自动进入对比模式
      diffMode.value = true     // 开启差异对比模式
      isEditing.value = false
      
      // 如果有用户建议，清空建议框（避免重复使用）
      if (userSuggestions.value.trim()) {
        ElMessageBox.confirm(
          '改造完成！是否清空本次改造要求？',
          '提示',
          {
            confirmButtonText: '清空',
            cancelButtonText: '保留',
            type: 'info'
          }
        ).then(() => {
          userSuggestions.value = ''
        }).catch(() => {})
      }
      
    } catch (error: any) {
      revisingProgress.value = ''
      ElMessage.error({
        message: error.response?.data?.detail || '改造失败，请重试',
        duration: 5000,
        showClose: true
      })
    } finally {
      revising.value = false
    }
  }).catch(() => {})
}

// 保存编辑的内容
const saveEditedContent = async () => {
  if (!selectedVersion.value) {
    ElMessage.warning('请先选择一个改造版本')
    return
  }
  
  if (editedContent.value === selectedVersion.value.revised_content) {
    ElMessage.info('内容未修改')
    isEditing.value = false
    return
  }
  
  saving.value = true
  try {
    await userChapterAPI.updateVersionContent(
      selectedVersion.value.version_id,
      editedContent.value
    )
    
    const wordDiff = editedContent.value.length - selectedVersion.value.revised_content.length
    const diffText = wordDiff > 0 ? `增加了 ${wordDiff} 字` : wordDiff < 0 ? `精简了 ${Math.abs(wordDiff)} 字` : '字数未变'
    
    ElMessage.success(`保存成功！${diffText}`)
    selectedVersion.value.revised_content = editedContent.value
    isEditing.value = false
    await fetchChapterDetail()
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

// 取消编辑
const cancelEdit = () => {
  editedContent.value = selectedVersion.value.revised_content
  isEditing.value = false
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

// 复制内容
const copyRevisedContent = async () => {
  if (!selectedVersion.value) {
    ElMessage.warning('请先选择一个改造版本')
    return
  }
  
  const contentToCopy = isEditing.value ? editedContent.value : selectedVersion.value.revised_content
  
  try {
    await navigator.clipboard.writeText(contentToCopy)
    ElMessage.success('✅ 复制成功！')
  } catch (error) {
    const textarea = document.createElement('textarea')
    textarea.value = contentToCopy
    textarea.style.position = 'fixed'
    textarea.style.opacity = '0'
    document.body.appendChild(textarea)
    textarea.select()
    
    try {
      document.execCommand('copy')
      ElMessage.success('✅ 复制成功！')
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
    <!-- 页面头部 -->
    <div class="page-header">
      <div class="header-left">
        <el-button @click="router.back()" :icon="'ArrowLeft'" circle size="large" />
        <div class="header-title">
          <h1>{{ chapterDetail?.chapter_title }}</h1>
          <span class="subtitle">章节润色</span>
        </div>
      </div>
      <div class="header-actions">
        <el-radio-group v-model="compareMode" v-if="selectedVersion" size="large">
          <el-radio-button :value="false">单独显示</el-radio-button>
          <el-radio-button :value="true">对比查看</el-radio-button>
        </el-radio-group>
        <el-switch
          v-if="compareMode && selectedVersion"
          v-model="diffMode"
          active-text="差异高亮"
          inactive-text="普通对比"
          size="large"
        />
      </div>
    </div>

    <div class="content-section" v-if="chapterDetail">
      <!-- 改造设置卡片 -->
      <el-card class="settings-card">
        <template #header>
          <div class="card-header">
            <div class="header-title-group">
              <el-icon :size="20"><Setting /></el-icon>
              <span>改造设置</span>
            </div>
            <div class="version-selector" v-if="chapterDetail.versions && chapterDetail.versions.length > 0">
              <span class="version-label">版本：</span>
              <el-select 
                v-model="selectedVersion" 
                placeholder="选择版本" 
                size="default"
                style="width: 200px;"
                value-key="version_id"
              >
                <el-option
                  v-for="version in chapterDetail.versions"
                  :key="version.version_id"
                  :label="`版本 ${chapterDetail.versions.length - chapterDetail.versions.indexOf(version)}`"
                  :value="version"
                >
                  <div class="version-option">
                    <span>版本 {{ chapterDetail.versions.length - chapterDetail.versions.indexOf(version) }}</span>
                    <el-tag size="small">{{ version.style_reference }}</el-tag>
                  </div>
                </el-option>
              </el-select>
              <el-tooltip content="系统最多保留最近3个版本" placement="bottom">
                <el-icon style="color: #6b7280; cursor: help;"><InfoFilled /></el-icon>
              </el-tooltip>
            </div>
          </div>
        </template>
        
        <div class="settings-content">
          <!-- 风格选择 -->
          <div class="setting-row">
            <label class="setting-label">经典风格</label>
            <el-select 
              v-model="selectedNovelId" 
              placeholder="选择经典小说风格（可选）" 
              style="flex: 1;"
              clearable
            >
              <el-option
                v-for="novel in novels"
                :key="novel.novel_id"
                :label="`${novel.novel_name}（${novel.author}）`"
                :value="novel.novel_id"
              >
                <div style="display: flex; align-items: center; gap: 8px;">
                  <span>{{ novel.novel_name }}</span>
                  <el-tag v-if="novel.has_guidelines" type="success" size="small">纲领</el-tag>
                  <el-tag v-if="novel.chapters_analyzed > 0" size="small">{{ novel.chapters_analyzed }}章</el-tag>
                </div>
              </el-option>
            </el-select>
            
            <el-checkbox 
              v-if="selectedNovelId"
              v-model="useGuidelines" 
              :disabled="!novels.find(n => n.novel_id === selectedNovelId)?.has_guidelines"
              style="margin-left: 12px;"
            >
              使用写作纲领
            </el-checkbox>
          </div>
          
          <!-- 大纲参考 -->
          <div class="setting-row">
            <label class="setting-label">大纲参考</label>
            <el-checkbox v-model="useOutline" :disabled="outlines.length === 0">
              参考大纲设定
            </el-checkbox>
            
            <el-select 
              v-if="useOutline && outlines.length > 0" 
              v-model="selectedOutlineId" 
              placeholder="选择大纲" 
              style="flex: 1; margin-left: 12px;"
            >
              <el-option
                v-for="outline in outlines"
                :key="outline.outline_id"
                :label="outline.novel_title"
                :value="outline.outline_id"
              />
            </el-select>
          </div>
          
          <!-- 用户意见 -->
          <div class="setting-row full-width">
            <label class="setting-label">
              改造要求
              <el-tooltip content="输入您的具体要求，AI会根据要求进行针对性改造" placement="top">
                <el-icon style="margin-left: 4px; color: #909399;"><QuestionFilled /></el-icon>
              </el-tooltip>
            </label>
            <el-input
              v-model="userSuggestions"
              type="textarea"
              :rows="3"
              placeholder="例如：增强打斗场面描写、突出主角心理活动、加快节奏等..."
              maxlength="500"
              show-word-limit
            />
          </div>
          
          <!-- 操作按钮 -->
          <div class="action-buttons">
            <el-button 
              type="primary" 
              size="large"
              @click="handleRevise" 
              :loading="revising"
              :disabled="revising"
            >
              <el-icon v-if="!revising"><MagicStick /></el-icon>
              <span v-if="revising" class="loading-text">
                <el-icon class="is-loading"><Loading /></el-icon>
                {{ revisingProgress || 'AI改造中...' }}
              </span>
              <span v-else>
                {{ chapterDetail?.versions?.length > 0 ? '再次改造' : '开始AI改造' }}
              </span>
            </el-button>
            
            <el-button 
              v-if="selectedVersion && !selectedVersion.is_published"
              type="success" 
              size="large"
              @click="publishVersion(selectedVersion.version_id)"
            >
              <el-icon><Upload /></el-icon>
              发布版本
            </el-button>
          </div>
        </div>
      </el-card>

      <!-- 内容展示 -->
      <div v-if="compareMode && selectedVersion" class="compare-view">
        <!-- 差异对比模式 -->
        <el-card v-if="diffMode" class="diff-card">
          <template #header>
            <div class="content-header">
              <div class="title-group">
                <span class="content-title">文本差异对比</span>
                <el-tag type="info" size="small">{{ selectedVersion.style_reference }}</el-tag>
              </div>
              <div class="actions-group">
                <el-tooltip content="关闭差异对比">
                  <el-button 
                    @click="diffMode = false"
                    :icon="'Close'"
                    circle
                    size="small"
                  />
                </el-tooltip>
              </div>
            </div>
          </template>
          <TextDiffViewer 
            :original-text="chapterDetail.original_content"
            :revised-text="selectedVersion.revised_content"
          />
        </el-card>
        
        <!-- 普通对比模式 -->
        <el-row v-else :gutter="20">
          <!-- 原文 -->
          <el-col :span="12">
            <el-card class="content-card">
              <template #header>
                <div class="content-header">
                  <span class="content-title">原文</span>
                  <el-tag>{{ originalWordCount }} 字</el-tag>
                </div>
              </template>
              <div class="content-display">
                {{ chapterDetail.original_content }}
              </div>
            </el-card>
          </el-col>
          
          <!-- 改造后 -->
          <el-col :span="12">
            <el-card class="content-card revised-card">
              <template #header>
                <div class="content-header">
                  <div class="title-group">
                    <span class="content-title">改造后</span>
                    <el-tag v-if="isEditing" type="warning" size="small">编辑中</el-tag>
                  </div>
                  <div class="actions-group">
                    <el-tag type="success">
                      {{ revisedWordCount }} 字
                      <span v-if="wordCountDiff !== 0" style="margin-left: 4px;">
                        ({{ wordCountDiff > 0 ? '+' : '' }}{{ wordCountDiff }})
                      </span>
                    </el-tag>
                    <div class="icon-buttons">
                      <el-tooltip content="编辑内容" v-if="!isEditing">
                        <el-button 
                          @click="isEditing = true"
                          :icon="'Edit'"
                          circle
                          size="small"
                        />
                      </el-tooltip>
                      <el-tooltip content="保存修改" v-if="isEditing">
                        <el-button 
                          type="success"
                          @click="saveEditedContent"
                          :loading="saving"
                          :icon="'Check'"
                          circle
                          size="small"
                        />
                      </el-tooltip>
                      <el-tooltip content="取消编辑" v-if="isEditing">
                        <el-button 
                          @click="cancelEdit"
                          :icon="'Close'"
                          circle
                          size="small"
                        />
                      </el-tooltip>
                      <el-tooltip content="复制内容" v-if="!isEditing">
                        <el-button 
                          @click="copyRevisedContent"
                          :icon="'DocumentCopy'"
                          circle
                          size="small"
                        />
                      </el-tooltip>
                    </div>
                  </div>
                </div>
              </template>
              <div class="content-display revised-content">
                <el-input
                  v-if="isEditing"
                  v-model="editedContent"
                  type="textarea"
                  :autosize="{ minRows: 20, maxRows: 40 }"
                  class="content-textarea"
                />
                <div v-else class="content-text">
                  {{ editedContent }}
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </div>

      <!-- 单独显示模式 -->
      <div v-else-if="selectedVersion" class="single-view">
        <el-card class="content-card revised-card">
          <template #header>
            <div class="content-header">
              <div class="title-group">
                <span class="content-title">改造后的章节</span>
                <el-tag>{{ selectedVersion.style_reference }}</el-tag>
                <el-tag v-if="isEditing" type="warning" size="small">编辑中</el-tag>
              </div>
              <div class="actions-group">
                <el-tag type="success">
                  {{ revisedWordCount }} 字
                  <span v-if="wordCountDiff !== 0" style="margin-left: 4px;">
                    ({{ wordCountDiff > 0 ? '+' : '' }}{{ wordCountDiff }})
                  </span>
                </el-tag>
                <div class="icon-buttons">
                  <el-tooltip content="编辑内容" v-if="!isEditing">
                    <el-button 
                      @click="isEditing = true"
                      :icon="'Edit'"
                      circle
                      size="small"
                    />
                  </el-tooltip>
                  <el-tooltip content="保存修改" v-if="isEditing">
                    <el-button 
                      type="success"
                      @click="saveEditedContent"
                      :loading="saving"
                      :icon="'Check'"
                      circle
                      size="small"
                    />
                  </el-tooltip>
                  <el-tooltip content="取消编辑" v-if="isEditing">
                    <el-button 
                      @click="cancelEdit"
                      :icon="'Close'"
                      circle
                      size="small"
                    />
                  </el-tooltip>
                  <el-tooltip content="复制内容" v-if="!isEditing">
                    <el-button 
                      @click="copyRevisedContent"
                      :icon="'DocumentCopy'"
                      circle
                      size="small"
                    />
                  </el-tooltip>
                </div>
              </div>
            </div>
          </template>
          <div class="content-display revised-content">
            <el-input
              v-if="isEditing"
              v-model="editedContent"
              type="textarea"
              :autosize="{ minRows: 20, maxRows: 40 }"
              class="content-textarea"
            />
            <div v-else class="content-text">
              {{ editedContent }}
            </div>
          </div>
        </el-card>
      </div>

      <!-- 原始章节 -->
      <div v-else class="single-view">
        <el-card class="content-card">
          <template #header>
            <div class="content-header">
              <span class="content-title">原始章节</span>
              <el-tag>{{ originalWordCount }} 字</el-tag>
            </div>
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
  min-height: 100vh;
  background: #f8f9fa;
  padding: 24px 60px;
}

/* 页面头部 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 20px 24px;
  background: linear-gradient(to right, #ffffff, #f9fafb);
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  border: 1px solid #e5e7eb;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-title h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #1f2937;
}

.subtitle {
  font-size: 13px;
  color: #6b7280;
  margin-left: 8px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-actions .el-radio-group {
  background: #f3f4f6;
  padding: 4px;
  border-radius: 8px;
}

.header-actions .el-switch {
  --el-switch-on-color: #10b981;
}

/* 内容区域 */
.content-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* 设置卡片 */
.settings-card {
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  transition: box-shadow 0.2s ease;
}

.settings-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.settings-card :deep(.el-card__header) {
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
  padding: 16px 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-title-group {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #1f2937;
}

.version-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  background: #f3f4f6;
  border-radius: 8px;
}

.version-label {
  font-size: 14px;
  color: #374151;
  font-weight: 600;
}

.version-selector .el-select {
  border-radius: 6px;
}

.version-option {
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: space-between;
  width: 100%;
}

/* 设置内容 */
.settings-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 4px 0;
}

.setting-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.setting-row.full-width {
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
}

.setting-label {
  font-size: 14px;
  font-weight: 600;
  color: #374151;
  min-width: 80px;
  display: flex;
  align-items: center;
}

.action-buttons {
  display: flex;
  gap: 12px;
  padding-top: 20px;
  margin-top: 12px;
  border-top: 2px solid #f3f4f6;
}

.action-buttons .el-button {
  font-weight: 500;
  transition: all 0.2s ease;
}

.action-buttons .el-button:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
}

.loading-text {
  display: flex;
  align-items: center;
  gap: 8px;
}

.loading-text .is-loading {
  animation: rotating 1.5s linear infinite;
}

@keyframes rotating {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

/* 内容卡片 */
.content-card {
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  height: 100%;
}

.diff-card {
  border-radius: 12px;
  border: 1px solid #e5e7eb;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  height: 650px;
}

.diff-card :deep(.el-card__body) {
  padding: 0;
  height: calc(100% - 60px);
}

.diff-card :deep(.el-card__header) {
  background: linear-gradient(to right, #f0f9ff, #fef3c7);
  border-bottom: 2px solid #e5e7eb;
  padding: 14px 20px;
}

.content-card :deep(.el-card__header) {
  background: #f9fafb;
  border-bottom: 1px solid #e5e7eb;
  padding: 14px 20px;
}

.revised-card :deep(.el-card__header) {
  background: #fef3c7;
  border-bottom: 1px solid #fde68a;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.title-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.content-title {
  font-size: 15px;
  font-weight: 600;
  color: #1f2937;
}

.actions-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.icon-buttons {
  display: flex;
  gap: 6px;
}

/* 内容显示区域 */
.content-display {
  line-height: 2;
  white-space: pre-wrap;
  word-wrap: break-word;
  min-height: 500px;
  max-height: 700px;
  overflow-y: auto;
  padding: 20px;
  font-size: 15px;
  color: #1f2937;
  background: #ffffff;
}

.revised-content {
  background: #fffbeb;
}

.content-text {
  white-space: pre-wrap;
  word-wrap: break-word;
}

.content-textarea :deep(textarea) {
  line-height: 2;
  font-size: 15px;
  color: #1f2937;
  border: 1px solid #e5e7eb;
  background: white;
  padding: 12px;
  border-radius: 8px;
}

.content-textarea :deep(.el-textarea__inner) {
  box-shadow: none;
}

.content-textarea :deep(.el-textarea__inner):focus {
  border-color: #3b82f6;
}

/* 对比视图 */
.compare-view {
  width: 100%;
  animation: fadeIn 0.3s ease-in-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 单独视图 */
.single-view {
  width: 100%;
  animation: fadeIn 0.3s ease-in-out;
}

.single-view .content-card {
  max-width: 1200px;
  margin: 0 auto;
}

/* 滚动条样式 */
.content-display::-webkit-scrollbar {
  width: 6px;
}

.content-display::-webkit-scrollbar-track {
  background: #f3f4f6;
  border-radius: 3px;
}

.content-display::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.content-display::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}

/* 响应式 */
@media (max-width: 1400px) {
  .revise-container {
    padding: 20px 30px;
  }
  
  .diff-card {
    height: 550px;
  }
}

@media (max-width: 768px) {
  .revise-container {
    padding: 16px 20px;
  }
  
  .page-header {
    flex-direction: column;
    gap: 16px;
    align-items: flex-start;
  }
  
  .header-actions {
    width: 100%;
    justify-content: space-between;
  }
  
  .diff-card {
    height: 500px;
  }
  
  .diff-content {
    grid-template-columns: 1fr;
  }
  
  .action-buttons {
    flex-direction: column;
    width: 100%;
  }
  
  .action-buttons .el-button {
    width: 100%;
  }
  
  .setting-row {
    flex-direction: column;
    align-items: stretch;
  }
  
  .setting-label {
    min-width: auto;
  }
}
</style>
