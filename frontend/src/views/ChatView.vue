<template>
  <div class="chat-container">
    <div class="chat-header">
      <h1>💬 AI 创作助手 - 贾维斯</h1>
      <div class="header-actions">
        <button @click="loadHistory" class="btn-secondary" title="刷新历史">
          🔄 刷新
        </button>
        <button @click="clearHistory" class="btn-danger" title="清空历史">
          🗑️ 清空
        </button>
      </div>
    </div>

    <div class="chat-messages" ref="messagesContainer">
      <div
        v-for="msg in messages"
        :key="msg.message_id || msg.tempId"
        :class="['message', msg.role]"
      >
        <div class="message-info">
          <div class="message-avatar">
            {{ msg.role === 'user' ? '👤' : '🤖' }}
          </div>
          <div class="message-name">
            {{ msg.role === 'user' ? '圣帝雪莲' : '贾维斯' }}
          </div>
        </div>
        <div class="message-content">
          <div class="message-text">
            <span v-html="formatMessage(msg.content)"></span>
          </div>
          <div class="message-footer">
            <div class="message-time">
              {{ formatTime(msg.created_at) }}
            </div>
            <button 
              @click="copyMessage(msg.content)" 
              class="btn-copy"
              title="复制内容"
            >
              📋 复制
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="chat-input-area">
      <!-- 模型选择 -->
      <div class="model-selector">
        <label>🤖 模型：</label>
        <select v-model="selectedModel" class="model-select">
          <option v-for="model in availableModels" :key="model.id" :value="model.id">
            {{ model.icon }} {{ model.name }}
          </option>
        </select>
        <span class="model-description">{{ currentModelDescription }}</span>
      </div>

      <!-- 输入框 -->
      <div class="chat-input-container">
        <textarea
          v-model="inputMessage"
          @keydown.enter.exact.prevent="sendMessage"
          placeholder="输入你的问题...（按 Enter 发送，Shift+Enter 换行）"
          class="chat-input"
          rows="3"
          :disabled="isLoading"
        ></textarea>
        <button
          @click="sendMessage"
          :disabled="!inputMessage.trim() || isLoading"
          class="btn-send"
        >
          {{ isLoading ? '发送中...' : '发送 📤' }}
        </button>
      </div>
    </div>

    <!-- Toast 提示 -->
    <transition name="toast">
      <div v-if="copyToast.show" class="toast">
        {{ copyToast.message }}
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { chatAPI } from '@/api'

interface Message {
  message_id?: number
  tempId?: string
  role: 'user' | 'assistant'
  content: string
  created_at?: string
  isStreaming?: boolean  // 标记是否正在流式接收
}

const messages = ref<Message[]>([])
const inputMessage = ref('')
const isLoading = ref(false)
const messagesContainer = ref<HTMLElement>()
const copyToast = ref<{ show: boolean; message: string }>({ show: false, message: '' })
const streamingMessageIndex = ref<number>(-1)  // 当前正在流式接收的消息索引
const availableModels = ref<any[]>([])
const selectedModel = ref<string>('qwen3-max-preview')
const currentModelDescription = ref<string>('')

// 加载可用模型
const loadModels = async () => {
  try {
    const res: any = await chatAPI.getModels()
    availableModels.value = res.models || []
    selectedModel.value = res.default_model || 'qwen3-max-preview'
    updateModelDescription()
  } catch (error) {
    console.error('加载模型列表失败:', error)
  }
}

// 更新模型描述
const updateModelDescription = () => {
  const model = availableModels.value.find(m => m.id === selectedModel.value)
  currentModelDescription.value = model ? model.description : ''
}

// 监听模型切换
import { watch } from 'vue'
watch(selectedModel, () => {
  updateModelDescription()
})

// 加载聊天历史
const loadHistory = async () => {
  try {
    const res: any = await chatAPI.getHistory(50)
    messages.value = res.messages || []
    await nextTick()
    scrollToBottom()
  } catch (error) {
    console.error('加载历史失败:', error)
  }
}

// 清空聊天历史
const clearHistory = async () => {
  if (!confirm('确定要清空所有聊天记录吗？')) {
    return
  }

  try {
    await chatAPI.clearHistory()
    messages.value = []
    alert('聊天历史已清空')
  } catch (error) {
    console.error('清空历史失败:', error)
    alert('清空失败，请重试')
  }
}

// 发送消息
const sendMessage = async () => {
  const message = inputMessage.value.trim()
  if (!message || isLoading.value) return

  // 添加用户消息到界面
  const userMessage: Message = {
    tempId: Date.now().toString(),
    role: 'user',
    content: message,
    created_at: new Date().toISOString()
  }
  messages.value.push(userMessage)
  inputMessage.value = ''
  isLoading.value = true

  await nextTick()
  scrollToBottom()

  // 创建AI消息对象（立即添加到界面，内容为空）
  const assistantMessage: Message = {
    tempId: Date.now().toString() + '_ai',
    role: 'assistant',
    content: '',
    created_at: new Date().toISOString(),
    isStreaming: true
  }
  messages.value.push(assistantMessage)
  streamingMessageIndex.value = messages.value.length - 1

  try {
    // 调用流式API（传入选中的模型）
    const response = await chatAPI.sendMessage(message, undefined, selectedModel.value)

    if (!response.ok) {
      throw new Error('请求失败')
    }

    // 读取流式响应
    const reader = response.body?.getReader()
    const decoder = new TextDecoder()

    if (!reader) {
      throw new Error('无法读取响应流')
    }

    let buffer = ''  // 用于处理不完整的数据块
    isLoading.value = false  // 开始接收数据后就取消加载状态

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      // 解码数据块
      const chunk = decoder.decode(value, { stream: false })
      buffer += chunk
      
      // 按行分割
      const lines = buffer.split('\n')
      
      // 保留最后一个可能不完整的行
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6).trim()
          if (data === '[DONE]') {
            // 流结束
            console.log('流式接收完成')
            continue
          }
          if (data) {
            // 调试：打印接收到的数据
            console.log('收到数据片段:', data)
            
            // 直接修改数组中的消息对象
            const msgIndex = streamingMessageIndex.value
            if (msgIndex >= 0 && msgIndex < messages.value.length) {
              messages.value[msgIndex].content += data
              // 强制触发响应式更新 - 创建新对象
              messages.value = [...messages.value]
              console.log('当前内容长度:', messages.value[msgIndex].content.length)
              
              // 立即滚动到底部（同步执行）
              scrollToBottom()
              
              // 强制浏览器立即渲染（触发重排）
              if (messagesContainer.value) {
                void messagesContainer.value.offsetHeight
              }
            }
          }
        }
      }
    }

    // 标记流式接收结束
    assistantMessage.isStreaming = false
    streamingMessageIndex.value = -1

    // 延迟一下再重新加载历史，确保后端已保存
    setTimeout(async () => {
      await loadHistory()
    }, 500)
  } catch (error) {
    console.error('发送消息失败:', error)
    isLoading.value = false
    assistantMessage.isStreaming = false
    streamingMessageIndex.value = -1

    // 更新消息为错误提示
    assistantMessage.content = '抱歉，发送消息失败，请重试。'
  }
}

// 格式化消息内容（支持换行）
const formatMessage = (content: string) => {
  return content.replace(/\n/g, '<br>')
}

// 格式化时间
const formatTime = (time?: string) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 滚动到底部
const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 显示提示消息
const showToast = (message: string) => {
  copyToast.value = { show: true, message }
  setTimeout(() => {
    copyToast.value.show = false
  }, 2000)
}

// 复制消息内容
const copyMessage = async (content: string) => {
  try {
    // 移除 HTML 标签，只保留纯文本
    const plainText = content.replace(/<br>/g, '\n').replace(/<[^>]*>/g, '')
    
    // 使用 Clipboard API 复制
    await navigator.clipboard.writeText(plainText)
    
    // 显示成功提示
    showToast('✅ 复制成功')
  } catch (error) {
    console.error('复制失败:', error)
    
    // 降级方案：使用传统方法
    try {
      const textarea = document.createElement('textarea')
      textarea.value = content.replace(/<br>/g, '\n').replace(/<[^>]*>/g, '')
      textarea.style.position = 'fixed'
      textarea.style.opacity = '0'
      document.body.appendChild(textarea)
      textarea.select()
      document.execCommand('copy')
      document.body.removeChild(textarea)
      showToast('✅ 复制成功')
    } catch (fallbackError) {
      showToast('❌ 复制失败')
    }
  }
}

// 页面加载时获取历史记录和模型列表
onMounted(() => {
  loadModels()
  loadHistory()
})
</script>

<style scoped>
.chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 80px);
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 20px;
  border-bottom: 2px solid #f0f0f0;
}

.chat-header h1 {
  margin: 0;
  font-size: 24px;
  color: #333;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.message {
  display: flex;
  gap: 12px;
  animation: fadeIn 0.3s ease-in;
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

.message.user {
  flex-direction: row-reverse;
}

.message-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}

.message-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
  background: #f5f5f5;
}

.message.user .message-avatar {
  background: #4CAF50;
}

.message.assistant .message-avatar {
  background: #2196F3;
}

.message-name {
  font-size: 12px;
  color: #666;
  font-weight: 500;
  white-space: nowrap;
}

.message-content {
  max-width: 70%;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.message.user .message-content {
  align-items: flex-end;
}

.message-text {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.message.user .message-text {
  background: #4CAF50;
  color: white;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-text {
  background: #f5f5f5;
  color: #333;
  border-bottom-left-radius: 4px;
}

.message-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 4px;
}

.message-time {
  font-size: 12px;
  color: #999;
  padding: 0 4px;
}

.btn-copy {
  padding: 4px 10px;
  background: transparent;
  color: #666;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 4px;
}

.btn-copy:hover {
  background: #f0f0f0;
  border-color: #999;
  color: #333;
  transform: translateY(-1px);
}

.btn-copy:active {
  transform: translateY(0);
}

.message.user .btn-copy {
  border-color: rgba(255, 255, 255, 0.5);
  color: rgba(255, 255, 255, 0.9);
}

.message.user .btn-copy:hover {
  background: rgba(255, 255, 255, 0.2);
  border-color: white;
  color: white;
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 8px 0;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #999;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.5;
  }
  30% {
    transform: translateY(-10px);
    opacity: 1;
  }
}

.chat-input-area {
  padding-top: 20px;
  border-top: 2px solid #f0f0f0;
}

.model-selector {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 8px;
}

.model-selector label {
  font-size: 14px;
  font-weight: 500;
  color: #333;
  white-space: nowrap;
}

.model-select {
  padding: 8px 12px;
  border: 2px solid #e0e0e0;
  border-radius: 6px;
  font-size: 14px;
  background: white;
  cursor: pointer;
  transition: border-color 0.3s;
  min-width: 200px;
}

.model-select:hover {
  border-color: #4CAF50;
}

.model-select:focus {
  outline: none;
  border-color: #4CAF50;
}

.model-description {
  font-size: 12px;
  color: #666;
  flex: 1;
}

.chat-input-container {
  display: flex;
  gap: 12px;
}

.chat-input {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  resize: none;
  font-family: inherit;
  transition: border-color 0.3s;
}

.chat-input:focus {
  outline: none;
  border-color: #4CAF50;
}

.chat-input:disabled {
  background: #f5f5f5;
  cursor: not-allowed;
}

.btn-send {
  padding: 12px 24px;
  background: #4CAF50;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.3s;
  white-space: nowrap;
}

.btn-send:hover:not(:disabled) {
  background: #45a049;
  transform: translateY(-2px);
  box-shadow: 0 4px 8px rgba(76, 175, 80, 0.3);
}

.btn-send:disabled {
  background: #ccc;
  cursor: not-allowed;
  transform: none;
}

.btn-secondary {
  padding: 8px 16px;
  background: #2196F3;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-secondary:hover {
  background: #1976D2;
  transform: translateY(-2px);
}

.btn-danger {
  padding: 8px 16px;
  background: #f44336;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s;
}

.btn-danger:hover {
  background: #d32f2f;
  transform: translateY(-2px);
}

/* 滚动条样式 */
.chat-messages::-webkit-scrollbar {
  width: 8px;
}

.chat-messages::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

.chat-messages::-webkit-scrollbar-thumb {
  background: #888;
  border-radius: 4px;
}

.chat-messages::-webkit-scrollbar-thumb:hover {
  background: #555;
}

/* Toast 提示样式 */
.toast {
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(0, 0, 0, 0.8);
  color: white;
  padding: 12px 24px;
  border-radius: 8px;
  font-size: 14px;
  z-index: 9999;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}

.toast-enter-from {
  opacity: 0;
  transform: translate(-50%, -50%) scale(0.8);
}

.toast-leave-to {
  opacity: 0;
  transform: translate(-50%, -50%) scale(0.8);
}
</style>
