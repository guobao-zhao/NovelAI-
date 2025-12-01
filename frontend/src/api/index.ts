import axios from 'axios'

// 创建axios实例
const request = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 180000, // 增加到3分钟,支持AI长时间处理
})

// 请求拦截器 - 自动添加Token
request.interceptors.request.use(
  (config) => {
    // 从localStorage获取token
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
      console.log('🔑 添加Token到请求:', config.url, 'Token前10位:', token.substring(0, 10))
    } else {
      console.log('⚠️  未找到Token:', config.url)
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器 - 处理认证错误
request.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    // 处理401未授权错误
    if (error.response && error.response.status === 401) {
      // 清除token
      localStorage.removeItem('access_token')
      localStorage.removeItem('user_info')
      // 跳转到登录页
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export default request

// ==================== API接口定义 ====================

// 用户认证和配置API
export const authAPI = {
  // 用户注册
  register: (data: { username: string; email: string; password: string }) =>
    request.post('/api/auth/register', data),
  
  // 用户登录
  login: (data: { username: string; password: string }) =>
    request.post('/api/auth/login', data),
  
  // 获取当前用户信息
  getCurrentUser: () => request.get('/api/user/me'),
}

// AI配置管理API
export const aiConfigAPI = {
  // 获取AI配置列表
  getConfigs: () => request.get('/api/user/ai-configs'),
  
  // 创建AI配置
  createConfig: (data: {
    provider: string
    api_key: string
    model_name: string
    api_base_url?: string
    config_name?: string
  }) => request.post('/api/user/ai-configs', data),
  
  // 更新AI配置
  updateConfig: (configId: number, data: {
    api_key?: string
    model_name?: string
    api_base_url?: string
    config_name?: string
  }) => request.put(`/api/user/ai-configs/${configId}`, data),
  
  // 激活AI配置
  activateConfig: (configId: number) =>
    request.put(`/api/user/ai-configs/${configId}/activate`),
  
  // 删除AI配置
  deleteConfig: (configId: number) =>
    request.delete(`/api/user/ai-configs/${configId}`),
  
  // 测试AI配置
  testConfig: (data: {
    provider: string
    api_key: string
    model_name: string
    api_base_url?: string
  }) => request.post('/api/user/ai-configs/test', data),
}
export const classicAPI = {
  // 创建经典小说
  createNovel: (data: any) => {
    const formData = new FormData()
    formData.append('novel_name', data.novel_name)
    formData.append('author', data.author)
    return request.post('/api/classic/create-novel', formData)
  },
  // 分析章节并合并到纲领（不保存章节）
  analyzeChapter: (novelId: number, content: string) => {
    const formData = new FormData()
    formData.append('content', content)
    return request.post(`/api/classic/novel/${novelId}/analyze-chapter`, formData)
  },
  // 获取小说列表
  getNovels: () => request.get('/api/classic/novels'),
  // 获取写作纲领
  getGuidelines: (novelId: number) => request.get(`/api/classic/novel/${novelId}/guidelines`),
  // 删除小说
  deleteNovel: (novelId: number) => request.delete(`/api/classic/novel/${novelId}`),
}

export const userChapterAPI = {
  // 上传用户章节
  uploadChapter: (data: FormData) => request.post('/api/user-chapter/upload', data),
  // 改造章节（支持再次改造和使用写作纲领）
  reviseChapter: (chapterId: number, novelId?: number, outlineId?: number, sourceContent?: string, useGuidelines: boolean = true, userSuggestions?: string) => {
    const params = new URLSearchParams()
    if (novelId) params.append('reference_novel_id', novelId.toString())
    if (outlineId) params.append('outline_id', outlineId.toString())
    
    // 使用 JSON body 发送参数
    const body: any = { use_guidelines: useGuidelines }
    if (sourceContent) body.source_content = sourceContent
    if (userSuggestions) body.user_suggestions = userSuggestions
    return request.post(`/api/user-chapter/${chapterId}/revise?${params.toString()}`, body)
  },
  // 更新版本内容
  updateVersionContent: (versionId: number, content: string) => 
    request.put(`/api/user-chapter/version/${versionId}/content`, { content }),
  // 获取用户章节列表
  getList: () => request.get('/api/user-chapter/list'),
  // 获取章节详情
  getDetail: (chapterId: number) => request.get(`/api/user-chapter/${chapterId}`),
  // 发布版本
  publishVersion: (versionId: number, platformUrl?: string) => 
    request.post(`/api/user-chapter/version/${versionId}/publish`, { platform_url: platformUrl }),
}

export const outlineAPI = {
  // 创建大纲
  createOutline: (data: any) => {
    const formData = new FormData()
    formData.append('novel_title', data.novel_title)
    formData.append('original_outline', data.original_outline)
    return request.post('/api/outline/create', formData)
  },
  // 优化整个大纲
  optimizeOutline: (outlineId: number) => request.post(`/api/outline/${outlineId}/optimize`),
  // 优化大纲的特定部分
  optimizeSection: (outlineId: number, sectionName: string, userRequirements?: string) => {
    const formData = new FormData()
    formData.append('section_name', sectionName)
    if (userRequirements) {
      formData.append('user_requirements', userRequirements)
    }
    return request.post(`/api/outline/${outlineId}/optimize-section`, formData)
  },
  // 获取大纲列表
  getList: () => request.get('/api/outline/list'),
  // 获取大纲详情
  getDetail: (outlineId: number) => request.get(`/api/outline/${outlineId}`),
  // 更新大纲（支持更新任意字段）
  updateOutline: (outlineId: number, data: any) => {
    const formData = new FormData()
    if (data.original_outline !== undefined) {
      formData.append('original_outline', data.original_outline)
    }
    if (data.optimized_outline !== undefined) {
      formData.append('optimized_outline', data.optimized_outline)
    }
    if (data.world_setting !== undefined) {
      formData.append('world_setting', typeof data.world_setting === 'string' ? data.world_setting : JSON.stringify(data.world_setting))
    }
    if (data.power_system !== undefined) {
      formData.append('power_system', typeof data.power_system === 'string' ? data.power_system : JSON.stringify(data.power_system))
    }
    if (data.character_profiles !== undefined) {
      formData.append('character_profiles', typeof data.character_profiles === 'string' ? data.character_profiles : JSON.stringify(data.character_profiles))
    }
    if (data.plot_structure !== undefined) {
      formData.append('plot_structure', typeof data.plot_structure === 'string' ? data.plot_structure : JSON.stringify(data.plot_structure))
    }
    return request.put(`/api/outline/${outlineId}`, formData)
  },
  // 删除大纲
  deleteOutline: (outlineId: number) => request.delete(`/api/outline/${outlineId}`)
}

export const chatAPI = {
  // 获取可用模型列表
  getModels: () => request.get('/api/chat/models'),
  // 发送聊天消息（流式）
  sendMessage: (message: string, model?: string) => {
    // 获取token
    const token = localStorage.getItem('access_token')
    const headers: any = {
      'Content-Type': 'application/json',
    }
    if (token) {
      headers['Authorization'] = `Bearer ${token}`
    }
    
    // 返回fetch用于接收流式数据
    return fetch(`http://localhost:8000/api/chat/send`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ 
        message, 
        model: model 
      })
    })
  },
  // 获取聊天历史
  getHistory: (limit: number = 50) => {
    const params = new URLSearchParams()
    params.append('limit', limit.toString())
    return request.get(`/api/chat/history?${params.toString()}`)
  },
  // 清空聊天历史
  clearHistory: () => {
    return request.delete(`/api/chat/history`)
  }
}

