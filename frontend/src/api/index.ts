import axios from 'axios'

// 创建axios实例
const request = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 180000, // 增加到3分钟,支持AI长时间处理
})

// 请求拦截器
request.interceptors.request.use(
  (config) => {
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
request.interceptors.response.use(
  (response) => {
    return response.data
  },
  (error) => {
    return Promise.reject(error)
  }
)

export default request

// API接口定义
export const classicAPI = {
  // 创建经典小说
  createNovel: (data: any) => {
    const formData = new FormData()
    formData.append('novel_name', data.novel_name)
    formData.append('author', data.author)
    return request.post('/api/classic/create-novel', formData)
  },
  // 上传经典章节
  uploadChapter: (data: FormData) => request.post('/api/classic/upload-chapter', data),
  // 获取小说列表
  getNovels: () => request.get('/api/classic/novels'),
  // 获取章节列表
  getChapters: (novelId: number) => request.get(`/api/classic/novel/${novelId}/chapters`),
  // 获取章节详情
  getChapterDetail: (chapterId: number) => request.get(`/api/classic/chapter/${chapterId}`),
}

export const userChapterAPI = {
  // 上传用户章节
  uploadChapter: (data: FormData) => request.post('/api/user-chapter/upload', data),
  // 改造章节（支持再次改造）
  reviseChapter: (chapterId: number, novelId?: number, outlineId?: number, sourceContent?: string) => {
    const params = new URLSearchParams()
    if (novelId) params.append('reference_novel_id', novelId.toString())
    if (outlineId) params.append('outline_id', outlineId.toString())
    
    // 使用 JSON body 发送 source_content（如果有的话）
    const body = sourceContent ? { source_content: sourceContent } : {}
    return request.post(`/api/user-chapter/${chapterId}/revise?${params.toString()}`, body)
  },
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

