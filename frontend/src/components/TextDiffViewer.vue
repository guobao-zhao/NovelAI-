<script setup lang="ts">
import { computed } from 'vue'
import DiffMatchPatch from 'diff-match-patch'

const props = defineProps<{
  originalText: string
  revisedText: string
}>()

const dmp = new DiffMatchPatch()

// 计算文本差异
const computeDiffs = () => {
  const diffs = dmp.diff_main(props.originalText, props.revisedText)
  dmp.diff_cleanupSemantic(diffs)
  return diffs
}

// 将差异转换为带样式的段落
const diffParagraphs = computed(() => {
  const diffs = computeDiffs()
  const paragraphs: Array<{
    type: 'equal' | 'delete' | 'insert'
    text: string
    index: number
  }> = []
  
  let index = 0
  diffs.forEach((diff) => {
    const [type, text] = diff
    const diffType = type === -1 ? 'delete' : type === 1 ? 'insert' : 'equal'
    
    // 按段落分割（保留换行）
    const lines = text.split('\n')
    lines.forEach((line, i) => {
      if (line || i < lines.length - 1) {
        paragraphs.push({
          type: diffType,
          text: line + (i < lines.length - 1 ? '\n' : ''),
          index: index++
        })
      }
    })
  })
  
  return paragraphs
})

// 生成改动摘要
const diffSummary = computed(() => {
  const diffs = computeDiffs()
  let additions = 0
  let deletions = 0
  let changes = 0
  
  diffs.forEach((diff) => {
    const [type, text] = diff
    const length = text.length
    if (type === 1) additions += length
    else if (type === -1) deletions += length
  })
  
  // 统计改动次数
  changes = diffs.filter(d => d[0] !== 0).length / 2
  
  return { additions, deletions, changes }
})
</script>

<template>
  <div class="text-diff-viewer">
    <!-- 差异摘要 -->
    <div class="diff-summary">
      <el-tag type="success" size="small">
        <el-icon><Plus /></el-icon>
        {{ diffSummary.additions }} 字
      </el-tag>
      <el-tag type="danger" size="small">
        <el-icon><Minus /></el-icon>
        {{ diffSummary.deletions }} 字
      </el-tag>
      <el-tag type="info" size="small">
        <el-icon><EditPen /></el-icon>
        {{ Math.ceil(diffSummary.changes) }} 处改动
      </el-tag>
    </div>
    
    <!-- 对比视图 -->
    <div class="diff-content">
      <!-- 原文 -->
      <div class="diff-column original-column">
        <div class="column-header">
          <span class="column-title">改造前</span>
          <el-tag size="small">{{ originalText.length }} 字</el-tag>
        </div>
        <div class="column-body">
          <div
            v-for="(para, idx) in diffParagraphs.filter(p => p.type !== 'insert')"
            :key="'orig-' + idx"
            :class="['diff-line', para.type]"
          >
            <span v-if="para.type === 'delete'" class="line-marker">-</span>
            <span class="line-content">{{ para.text }}</span>
          </div>
        </div>
      </div>
      
      <!-- 改造后 -->
      <div class="diff-column revised-column">
        <div class="column-header">
          <span class="column-title">改造后</span>
          <el-tag type="success" size="small">{{ revisedText.length }} 字</el-tag>
        </div>
        <div class="column-body">
          <div
            v-for="(para, idx) in diffParagraphs.filter(p => p.type !== 'delete')"
            :key="'rev-' + idx"
            :class="['diff-line', para.type]"
          >
            <span v-if="para.type === 'insert'" class="line-marker">+</span>
            <span class="line-content">{{ para.text }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.text-diff-viewer {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #ffffff;
  border-radius: 8px;
  overflow: hidden;
}

.diff-summary {
  display: flex;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(to right, #f9fafb, #fefce8);
  border-bottom: 2px solid #e5e7eb;
}

.diff-summary .el-tag {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 500;
  padding: 6px 12px;
  font-size: 13px;
}

.diff-content {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1px;
  flex: 1;
  overflow: hidden;
  background: #e5e7eb;
}

.diff-column {
  display: flex;
  flex-direction: column;
  background: #ffffff;
  overflow: hidden;
}

.column-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f9fafb;
  border-bottom: 2px solid #e5e7eb;
}

.original-column .column-header {
  background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
  border-bottom-color: #fca5a5;
}

.revised-column .column-header {
  background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
  border-bottom-color: #86efac;
}

.column-title {
  font-size: 15px;
  font-weight: 600;
  color: #374151;
}

.column-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  line-height: 2;
  font-size: 15px;
  color: #1f2937;
}

.diff-line {
  display: flex;
  padding: 2px 8px;
  margin: -2px -8px;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.diff-line.equal {
  background: transparent;
}

.diff-line.delete {
  background: #fee2e2;
  color: #991b1b;
  text-decoration: line-through;
  border-left: 3px solid #ef4444;
  padding-left: 12px;
}

.diff-line.insert {
  background: #d1fae5;
  color: #065f46;
  font-weight: 500;
  border-left: 3px solid #10b981;
  padding-left: 12px;
}

.line-marker {
  display: inline-block;
  width: 20px;
  flex-shrink: 0;
  font-weight: bold;
  margin-right: 8px;
  text-align: center;
}

.line-content {
  flex: 1;
}

/* 滚动条样式 */
.column-body::-webkit-scrollbar {
  width: 6px;
}

.column-body::-webkit-scrollbar-track {
  background: #f3f4f6;
}

.column-body::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.column-body::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>

