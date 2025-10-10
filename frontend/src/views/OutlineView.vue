<template>
  <div class="outline-container">
    <div class="page-header">
      <div class="header-left">
        <el-icon :size="32" color="#409EFF"><Document /></el-icon>
        <div class="header-text">
          <h1>小说大纲管理</h1>
          <p class="subtitle">构建完整的故事框架，让创作有章可循</p>
        </div>
      </div>
      <el-button type="primary" size="large" @click="openCreateDialog">
        <el-icon><Plus /></el-icon>
        创建大纲
      </el-button>
    </div>

    <!-- 大纲列表 -->
    <div class="outlines-grid" v-if="outlines.length > 0">
      <el-card 
        v-for="outline in outlines" 
        :key="outline.outline_id" 
        class="outline-card" 
        :class="{ 'has-optimization': outline.has_optimization }"
        shadow="hover"
      >
        <div class="outline-content">
          <div class="outline-icon">
            <el-icon :size="50"><DocumentCopy /></el-icon>
          </div>
          
          <div class="outline-info">
            <h3 class="outline-title">{{ outline.novel_title }}</h3>
            
            <div class="outline-stats">
              <div class="stat-item">
                <el-icon color="#909399"><Clock /></el-icon>
                <span>{{ formatTime(outline.created_at) }}</span>
              </div>
              <div class="stat-item" v-if="outline.has_optimization">
                <el-icon color="#67C23A"><CircleCheck /></el-icon>
                <span>已优化</span>
              </div>
              <div class="stat-item" v-else>
                <el-icon color="#E6A23C"><Warning /></el-icon>
                <span>待优化</span>
              </div>
            </div>
          </div>
        </div>

        <div class="outline-actions">
          <el-button 
            type="primary" 
            @click="viewOutline(outline.outline_id)"
            :icon="View"
          >
            查看详情
          </el-button>
          <el-button 
            v-if="!outline.has_optimization" 
            type="success" 
            @click="optimizeOutline(outline.outline_id)"
            :icon="MagicStick"
          >
            AI优化
          </el-button>
          <el-button 
            type="danger"
            text
            @click="deleteOutline(outline.outline_id)"
            :icon="Delete"
          >
          </el-button>
        </div>
      </el-card>
    </div>

    <el-empty 
      v-else 
      description="还没有创建小说大纲"
      :image-size="200"
    >
      <el-button type="primary" size="large" @click="openCreateDialog">
        <el-icon><Plus /></el-icon>
        创建第一个大纲
      </el-button>
    </el-empty>

    <!-- 创建大纲对话框 -->
    <el-dialog 
      v-model="createDialogVisible" 
      title="创建小说大纲" 
      width="900px"
      :close-on-click-modal="false"
    >
      <el-form :model="outlineForm" label-width="100px">
        <el-form-item label="小说标题">
          <el-input v-model="outlineForm.novel_title" placeholder="请输入小说标题" />
        </el-form-item>
        <el-form-item label="大纲内容">
          <el-input
            v-model="outlineForm.original_outline"
            type="textarea"
            :rows="15"
            placeholder="请输入您的小说大纲,包括主要情节、人物设定、世界观等..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreateOutline" :loading="creating">
          创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 大纲详情对话框 -->
    <el-dialog 
      v-model="detailDialogVisible" 
      :title="`${currentOutline?.novel_title || ''} - 大纲详情`"
      width="95%"
      :close-on-click-modal="false"
      top="3vh"
    >
      <div v-if="currentOutline" class="outline-detail">
        <el-tabs v-model="activeTab" class="detail-tabs">
          <!-- 原始大纲 -->
          <el-tab-pane label="📝 原始大纲" name="original">
            <div class="tab-content-wrapper">
              <div class="action-bar">
                <div class="action-buttons">
                  <el-button type="primary" size="large" @click="saveSection('original_outline')" :loading="saving">
                    <el-icon><DocumentChecked /></el-icon>
                    保存修改
                  </el-button>
                </div>
              </div>
              <div class="content-area">
                <el-input
                  v-model="editContent.original"
                  type="textarea"
                  :rows="18"
                  placeholder="请输入原始大纲内容..."
                  class="edit-textarea"
                />
              </div>
            </div>
          </el-tab-pane>

          <!-- 优化后大纲 -->
          <el-tab-pane label="✨ 优化后大纲" name="optimized" v-if="currentOutline.optimized_outline">
            <div class="tab-content-wrapper">
              <div class="action-bar">
                <el-input
                  v-model="requirements.optimized"
                  placeholder="💡 可选:输入您的具体优化要求,如'增强情节张力'、'补充更多细节'等..."
                  class="requirement-input"
                />
                <div class="action-buttons">
                  <el-button type="primary" size="large" @click="saveSection('optimized_outline')" :loading="saving">
                    <el-icon><DocumentChecked /></el-icon>
                    保存修改
                  </el-button>
                  <el-button type="success" size="large" @click="optimizeSection('optimized_outline')" :loading="optimizingSection">
                    <el-icon><MagicStick /></el-icon>
                    {{ optimizingSection ? 'AI优化中...' : 'AI智能优化' }}
                  </el-button>
                </div>
              </div>
              <div class="content-area">
                <el-input
                  v-model="editContent.optimized"
                  type="textarea"
                  :rows="16"
                  placeholder="优化后的大纲内容..."
                  class="edit-textarea"
                />
              </div>
            </div>
          </el-tab-pane>

          <!-- 世界观设定 -->
          <el-tab-pane label="🌍 世界观设定" name="world" v-if="currentOutline.world_setting">
            <div class="tab-content-wrapper">
              <div class="action-bar">
                <el-input
                  v-model="requirements.world"
                  placeholder="💡 可选:输入您的具体优化要求,如'增加更多势力门派'、'丰富地理环境'等..."
                  class="requirement-input"
                />
                <div class="action-buttons">
                  <el-button type="primary" size="large" @click="saveSection('world_setting')" :loading="saving">
                    <el-icon><DocumentChecked /></el-icon>
                    保存修改
                  </el-button>
                  <el-button type="success" size="large" @click="optimizeSection('world_setting')" :loading="optimizingSection">
                    <el-icon><MagicStick /></el-icon>
                    {{ optimizingSection ? 'AI优化中...' : 'AI智能优化' }}
                  </el-button>
                </div>
              </div>
              <div class="content-area">
                <el-input
                  v-model="editContent.world.description"
                  type="textarea"
                  :rows="18"
                  placeholder="描述小说的世界观设定,包括世界结构、势力分布、历史背景、文化特色等..."
                  class="edit-textarea"
                />
              </div>
            </div>
          </el-tab-pane>

          <!-- 实力体系 -->
          <el-tab-pane label="⚔️ 实力体系" name="power" v-if="currentOutline.power_system">
            <div class="tab-content-wrapper">
              <div class="action-bar">
                <el-input
                  v-model="requirements.power"
                  placeholder="💡 可选:输入您的具体优化要求,如'增加更多等级'、'完善突破条件'、'确保等级平衡'等..."
                  class="requirement-input"
                />
                <div class="action-buttons">
                  <el-button type="primary" size="large" @click="saveSection('power_system')" :loading="saving">
                    <el-icon><DocumentChecked /></el-icon>
                    保存修改
                  </el-button>
                  <el-button type="success" size="large" @click="optimizeSection('power_system')" :loading="optimizingSection">
                    <el-icon><MagicStick /></el-icon>
                    {{ optimizingSection ? 'AI优化中...' : 'AI智能优化' }}
                  </el-button>
                </div>
              </div>
              <div class="content-area">
                <el-form label-width="100px" class="edit-form">
                  <el-form-item label="等级划分">
                    <el-input
                      v-model="editContent.power.levelsStr"
                      type="textarea"
                      :rows="10"
                      placeholder="每个等级占3行,格式:\n等级名\n特征描述\n突破条件\n(空行分隔)"
                    />
                  </el-form-item>
                  <el-form-item label="体系规则">
                    <el-input v-model="editContent.power.rules" type="textarea" :rows="5" placeholder="描述实力体系的整体规则和特点..." />
                  </el-form-item>
                </el-form>
              </div>
            </div>
          </el-tab-pane>

          <!-- 角色设定 -->
          <el-tab-pane label="👥 角色设定" name="characters" v-if="currentOutline.character_profiles">
            <div class="tab-content-wrapper">
              <div class="action-bar">
                <el-input
                  v-model="requirements.characters"
                  placeholder="💡 可选:输入您的具体优化要求,如'让主角性格更鲜明'、'增加配角深度'等..."
                  class="requirement-input"
                />
                <div class="action-buttons">
                  <el-button type="primary" size="large" @click="saveSection('character_profiles')" :loading="saving">
                    <el-icon><DocumentChecked /></el-icon>
                    保存修改
                  </el-button>
                  <el-button type="success" size="large" @click="optimizeSection('character_profiles')" :loading="optimizingSection">
                    <el-icon><MagicStick /></el-icon>
                    {{ optimizingSection ? 'AI优化中...' : 'AI智能优化' }}
                  </el-button>
                </div>
              </div>
              <div class="content-area">
                <el-form label-width="120px" class="edit-form">
                  <h3 class="section-title">🌟 主角设定</h3>
                  <el-form-item label="姓名"><el-input v-model="editContent.characters.protagonist.name" placeholder="主角姓名" /></el-form-item>
                  <el-form-item label="背景"><el-input v-model="editContent.characters.protagonist.background" type="textarea" :rows="2" placeholder="主角的背景故事..." /></el-form-item>
                  <el-form-item label="性格"><el-input v-model="editContent.characters.protagonist.personality" type="textarea" :rows="2" placeholder="主角的性格特点..." /></el-form-item>
                  <el-form-item label="目标"><el-input v-model="editContent.characters.protagonist.goals" type="textarea" :rows="2" placeholder="主角的目标和追求..." /></el-form-item>
                  <el-form-item label="成长路线"><el-input v-model="editContent.characters.protagonist.growth_path" type="textarea" :rows="2" placeholder="主角的成长轨迹..." /></el-form-item>
                  
                  <h3 class="section-title">🤝 配角与反派</h3>
                  <el-form-item label="配角列表">
                    <el-input
                      v-model="editContent.characters.supportingStr"
                      type="textarea"
                      :rows="5"
                      placeholder="每个配角占3行,格式:\n姓名\n角色定位\n与主角关系\n(空行分隔)"
                    />
                  </el-form-item>
                  <el-form-item label="反派列表">
                    <el-input
                      v-model="editContent.characters.antagonistsStr"
                      type="textarea"
                      :rows="5"
                      placeholder="每个反派占3行,格式:\n姓名\n动机\n角色深度\n(空行分隔)"
                    />
                  </el-form-item>
                </el-form>
              </div>
            </div>
          </el-tab-pane>

          <!-- 情节结构 -->
          <el-tab-pane label="📖 情节结构" name="plot" v-if="currentOutline.plot_structure">
            <div class="tab-content-wrapper">
              <div class="action-bar">
                <el-input
                  v-model="requirements.plot"
                  placeholder="💡 可选:输入您的具体优化要求,如'增强高潮冲突'、'补充转折点'等..."
                  class="requirement-input"
                />
                <div class="action-buttons">
                  <el-button type="primary" size="large" @click="saveSection('plot_structure')" :loading="saving">
                    <el-icon><DocumentChecked /></el-icon>
                    保存修改
                  </el-button>
                  <el-button type="success" size="large" @click="optimizeSection('plot_structure')" :loading="optimizingSection">
                    <el-icon><MagicStick /></el-icon>
                    {{ optimizingSection ? 'AI优化中...' : 'AI智能优化' }}
                  </el-button>
                </div>
              </div>
              <div class="content-area">
                <el-form label-width="120px" class="edit-form">
                  <el-form-item label="开篇引入">
                    <el-input v-model="editContent.plot.opening" type="textarea" :rows="3" placeholder="描述故事的开篇引入..." />
                  </el-form-item>
                  <el-form-item label="发展阶段">
                    <el-input
                      v-model="editContent.plot.developmentStr"
                      type="textarea"
                      :rows="6"
                      placeholder="每行一个发展阶段,描述故事的推进过程..."
                    />
                  </el-form-item>
                  <el-form-item label="高潮冲突">
                    <el-input v-model="editContent.plot.climax" type="textarea" :rows="3" placeholder="描述故事的高潮冲突点..." />
                  </el-form-item>
                  <el-form-item label="结局走向">
                    <el-input v-model="editContent.plot.ending" type="textarea" :rows="3" placeholder="描述故事的结局走向..." />
                  </el-form-item>
                  <el-form-item label="关键转折点">
                    <el-input
                      v-model="editContent.plot.turningPointsStr"
                      type="textarea"
                      :rows="3"
                      placeholder="每行一个转折点,描述关键的剧情转折..."
                    />
                  </el-form-item>
                </el-form>
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
      
      <template #footer>
        <div style="display: flex; justify-content: space-between; width: 100%;">
          <div>
            <!-- 整体AI优化按钮 -->
            <el-button 
              v-if="currentOutline && !currentOutline.optimized_outline" 
              type="success" 
              @click="optimizeCurrentOutline"
              :loading="optimizing"
            >
              <el-icon><MagicStick /></el-icon>
              {{ optimizing ? 'AI优化中...' : 'AI优化整个大纲' }}
            </el-button>
          </div>
          
          <el-button @click="detailDialogVisible = false">关闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { outlineAPI } from '../api/index'

const outlines = ref<any[]>([])
const createDialogVisible = ref(false)
const detailDialogVisible = ref(false)
const creating = ref(false)
const optimizing = ref(false)
const optimizingSection = ref(false)
const saving = ref(false)
const activeTab = ref('original')

const outlineForm = ref({
  novel_title: '',
  original_outline: ''
})

const currentOutline = ref<any>(null)

// 编辑内容
const editContent = ref<any>({
  original: '',
  optimized: '',
  world: {
    description: ''
  },
  power: {
    levelsStr: '',
    rules: ''
  },
  characters: {
    protagonist: {
      name: '',
      background: '',
      personality: '',
      goals: '',
      growth_path: ''
    },
    supportingStr: '',
    antagonistsStr: ''
  },
  plot: {
    opening: '',
    developmentStr: '',
    climax: '',
    ending: '',
    turningPointsStr: ''
  }
})

// 用户优化要求
const requirements = ref({
  optimized: '',
  world: '',
  power: '',
  characters: '',
  plot: ''
})

// 加载大纲列表
const loadOutlines = async () => {
  try {
    const res: any = await outlineAPI.getList()
    outlines.value = res.outlines || []
  } catch (error) {
    ElMessage.error('加载大纲列表失败')
  }
}

// 打开创建对话框
const openCreateDialog = () => {
  outlineForm.value = {
    novel_title: '',
    original_outline: ''
  }
  createDialogVisible.value = true
}

// 创建大纲
const handleCreateOutline = async () => {
  if (!outlineForm.value.novel_title || !outlineForm.value.original_outline) {
    ElMessage.warning('请填写完整信息')
    return
  }
  
  creating.value = true
  try {
    await outlineAPI.createOutline(outlineForm.value)
    ElMessage.success('大纲创建成功')
    createDialogVisible.value = false
    loadOutlines()
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    creating.value = false
  }
}

// 查看大纲详情
const viewOutline = async (outlineId: number) => {
  try {
    const res: any = await outlineAPI.getDetail(outlineId)
    currentOutline.value = res
    activeTab.value = 'original'
    
    // 初始化编辑内容
    initEditContent(res)
    
    detailDialogVisible.value = true
  } catch (error) {
    ElMessage.error('加载大纲详情失败')
  }
}

// 初始化编辑内容
const initEditContent = (outline: any) => {
  editContent.value.original = outline.original_outline || ''
  editContent.value.optimized = outline.optimized_outline || ''
  
  // 世界观
  if (outline.world_setting) {
    // 如果是JSON格式,转换为字符串
    if (typeof outline.world_setting === 'object') {
      editContent.value.world.description = JSON.stringify(outline.world_setting, null, 2)
    } else {
      editContent.value.world.description = outline.world_setting || ''
    }
  }
  
  // 实力体系
  if (outline.power_system) {
    const ps = outline.power_system
    editContent.value.power.levelsStr = (ps.levels || []).map((l: any) => 
      `${l.name}\n${l.description}\n${l.requirements}`
    ).join('\n\n')
    editContent.value.power.rules = ps.rules || ''
  }
  
  // 角色
  if (outline.character_profiles) {
    const cp = outline.character_profiles
    editContent.value.characters.protagonist = { ...cp.protagonist }
    editContent.value.characters.supportingStr = (cp.supporting || []).map((s: any) =>
      `${s.name}\n${s.role}\n${s.relationship}`
    ).join('\n\n')
    editContent.value.characters.antagonistsStr = (cp.antagonists || []).map((a: any) =>
      `${a.name}\n${a.motivation}\n${a.depth}`
    ).join('\n\n')
  }
  
  // 情节
  if (outline.plot_structure) {
    const ps = outline.plot_structure
    editContent.value.plot.opening = ps.opening || ''
    editContent.value.plot.developmentStr = (ps.development || []).join('\n')
    editContent.value.plot.climax = ps.climax || ''
    editContent.value.plot.ending = ps.ending || ''
    editContent.value.plot.turningPointsStr = (ps.key_turning_points || []).join('\n')
  }
}

// 保存某个部分
const saveSection = async (sectionName: string) => {
  if (!currentOutline.value) return
  
  saving.value = true
  try {
    const updateData: any = {}
    
    if (sectionName === 'original_outline') {
      updateData.original_outline = editContent.value.original
    } else if (sectionName === 'optimized_outline') {
      updateData.optimized_outline = editContent.value.optimized
    } else if (sectionName === 'world_setting') {
      // 直接使用文本内容
      updateData.world_setting = editContent.value.world.description
    } else if (sectionName === 'power_system') {
      const levels = editContent.value.power.levelsStr.split('\n\n').filter((l: string) => l.trim()).map((block: string) => {
        const lines = block.split('\n').filter((l: string) => l.trim())
        return {
          name: lines[0] || '',
          description: lines[1] || '',
          requirements: lines[2] || ''
        }
      })
      updateData.power_system = {
        levels,
        rules: editContent.value.power.rules
      }
    } else if (sectionName === 'character_profiles') {
      const supporting = editContent.value.characters.supportingStr.split('\n\n').filter((l: string) => l.trim()).map((block: string) => {
        const lines = block.split('\n').filter((l: string) => l.trim())
        return {
          name: lines[0] || '',
          role: lines[1] || '',
          relationship: lines[2] || ''
        }
      })
      const antagonists = editContent.value.characters.antagonistsStr.split('\n\n').filter((l: string) => l.trim()).map((block: string) => {
        const lines = block.split('\n').filter((l: string) => l.trim())
        return {
          name: lines[0] || '',
          motivation: lines[1] || '',
          depth: lines[2] || ''
        }
      })
      updateData.character_profiles = {
        protagonist: editContent.value.characters.protagonist,
        supporting,
        antagonists
      }
    } else if (sectionName === 'plot_structure') {
      updateData.plot_structure = {
        opening: editContent.value.plot.opening,
        development: editContent.value.plot.developmentStr.split('\n').filter((l: string) => l.trim()),
        climax: editContent.value.plot.climax,
        ending: editContent.value.plot.ending,
        key_turning_points: editContent.value.plot.turningPointsStr.split('\n').filter((l: string) => l.trim())
      }
    }
    
    const res: any = await outlineAPI.updateOutline(currentOutline.value.outline_id, updateData)
    
    // 更新当前大纲数据
    currentOutline.value = {
      ...currentOutline.value,
      ...res
    }
    
    ElMessage.success('保存成功')
    loadOutlines()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 优化某个部分
const optimizeSection = async (sectionName: string) => {
  if (!currentOutline.value) return
  
  const reqKey = sectionName === 'optimized_outline' ? 'optimized' :
                 sectionName === 'world_setting' ? 'world' :
                 sectionName === 'power_system' ? 'power' :
                 sectionName === 'character_profiles' ? 'characters' : 'plot'
  
  const userReq = requirements.value[reqKey as keyof typeof requirements.value]
  
  optimizingSection.value = true
  
  // 显示优化进度提示
  const optimizeMessage = ElMessage({
    message: `🤖 AI正在优化${getSectionTitle(sectionName)},这可能需要30-60秒...`,
    type: 'info',
    duration: 0,
    showClose: false,
    customClass: 'optimizing-message'
  })
  
  try {
    const res: any = await outlineAPI.optimizeSection(
      currentOutline.value.outline_id, 
      sectionName,
      userReq || undefined
    )
    
    // 关闭进度提示
    optimizeMessage.close()
    
    // 更新对应内容
    if (sectionName === 'optimized_outline') {
      currentOutline.value.optimized_outline = res.optimized_content
      editContent.value.optimized = res.optimized_content
    } else if (sectionName === 'world_setting') {
      currentOutline.value.world_setting = res.optimized_content
      const ws = res.optimized_content
      editContent.value.world.factionsStr = (ws.factions || []).join('\n')
      editContent.value.world.geography = ws.geography || ''
      editContent.value.world.culture = ws.culture || ''
      editContent.value.world.history = ws.history || ''
      editContent.value.world.relationships = ws.relationships || ''
    } else if (sectionName === 'power_system') {
      currentOutline.value.power_system = res.optimized_content
      const ps = res.optimized_content
      editContent.value.power.levelsStr = (ps.levels || []).map((l: any) => 
        `${l.name}\n${l.description}\n${l.requirements}`
      ).join('\n\n')
      editContent.value.power.rules = ps.rules || ''
    } else if (sectionName === 'character_profiles') {
      currentOutline.value.character_profiles = res.optimized_content
      const cp = res.optimized_content
      editContent.value.characters.protagonist = { ...cp.protagonist }
      editContent.value.characters.supportingStr = (cp.supporting || []).map((s: any) =>
        `${s.name}\n${s.role}\n${s.relationship}`
      ).join('\n\n')
      editContent.value.characters.antagonistsStr = (cp.antagonists || []).map((a: any) =>
        `${a.name}\n${a.motivation}\n${a.depth}`
      ).join('\n\n')
    } else if (sectionName === 'plot_structure') {
      currentOutline.value.plot_structure = res.optimized_content
      const ps = res.optimized_content
      editContent.value.plot.opening = ps.opening || ''
      editContent.value.plot.developmentStr = (ps.development || []).join('\n')
      editContent.value.plot.climax = ps.climax || ''
      editContent.value.plot.ending = ps.ending || ''
      editContent.value.plot.turningPointsStr = (ps.key_turning_points || []).join('\n')
    }
    
    ElMessage({
      message: `✨ ${getSectionTitle(sectionName)}优化完成!`,
      type: 'success',
      duration: 3000
    })
    
    loadOutlines()
  } catch (error) {
    optimizeMessage.close()
    ElMessage.error('优化失败,请重试')
  } finally {
    optimizingSection.value = false
  }
}

// 获取部分标题
const getSectionTitle = (sectionName: string) => {
  const titles: any = {
    'optimized_outline': '优化后大纲',
    'world_setting': '世界观设定',
    'power_system': '实力体系',
    'character_profiles': '角色设定',
    'plot_structure': '情节结构'
  }
  return titles[sectionName] || sectionName
}

// 优化进度提示
let optimizeMessage: any = null

// 优化整个大纲
const optimizeOutline = async (outlineId: number) => {
  optimizing.value = true
  
  optimizeMessage = ElMessage({
    message: '🤖 AI正在深度分析和优化您的大纲，这可能需要1-3分钟，请耐心等待...',
    type: 'info',
    duration: 0,
    showClose: false,
    customClass: 'optimizing-message'
  })
  
  try {
    await outlineAPI.optimizeOutline(outlineId)
    
    if (optimizeMessage) {
      optimizeMessage.close()
    }
    
    ElMessage({
      message: '✨ 大纲优化完成!已生成完整的世界观、实力体系、角色设定和情节结构',
      type: 'success',
      duration: 5000,
      showClose: true
    })
    
    loadOutlines()
  } catch (error) {
    if (optimizeMessage) {
      optimizeMessage.close()
    }
    ElMessage.error('优化失败,请重试')
  } finally {
    optimizing.value = false
  }
}

// 优化当前查看的大纲
const optimizeCurrentOutline = async () => {
  if (!currentOutline.value) return
  
  optimizing.value = true
  
  optimizeMessage = ElMessage({
    message: '🤖 AI正在深度分析和优化您的大纲，这可能需要1-3分钟，请耐心等待...',
    type: 'info',
    duration: 0,
    showClose: false,
    customClass: 'optimizing-message'
  })
  
  try {
    const res: any = await outlineAPI.optimizeOutline(currentOutline.value.outline_id)
    currentOutline.value = {
      ...currentOutline.value,
      ...res
    }
    
    // 重新初始化编辑内容
    initEditContent(currentOutline.value)
    
    if (optimizeMessage) {
      optimizeMessage.close()
    }
    
    ElMessage({
      message: '✨ 大纲优化完成!您现在可以查看和编辑各个标签页的内容',
      type: 'success',
      duration: 5000,
      showClose: true
    })
    
    activeTab.value = 'optimized'
    loadOutlines()
  } catch (error) {
    if (optimizeMessage) {
      optimizeMessage.close()
    }
    ElMessage.error('优化失败,请重试')
  } finally {
    optimizing.value = false
  }
}

// 删除大纲
const deleteOutline = async (outlineId: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这个大纲吗?', '提示', {
      type: 'warning'
    })
    
    await outlineAPI.deleteOutline(outlineId)
    ElMessage.success('删除成功')
    loadOutlines()
  } catch (error) {
    // 用户取消或删除失败
  }
}

// 格式化时间
const formatTime = (timeStr: string) => {
  return new Date(timeStr).toLocaleString('zh-CN')
}

onMounted(() => {
  loadOutlines()
})
</script>

<style scoped>
.outline-container {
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

.outlines-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 24px;
}

.outline-card {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border-radius: 12px;
  overflow: hidden;
}

.outline-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
}

.outline-card.has-optimization {
  border: 2px solid #67C23A;
}

.outline-content {
  display: flex;
  gap: 20px;
  padding: 20px;
  align-items: flex-start;
}

.outline-icon {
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

.outline-info {
  flex: 1;
  min-width: 0;
}

.outline-title {
  margin: 0 0 12px 0;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.outline-stats {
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

.outline-actions {
  display: flex;
  gap: 8px;
  padding: 0 20px 20px 20px;
  border-top: 1px solid #EBEEF5;
  padding-top: 16px;
}

.outline-detail {
  height: 72vh;
}

.detail-tabs {
  height: 100%;
}

.detail-tabs :deep(.el-tabs__content) {
  height: calc(100% - 55px);
  overflow: hidden;
}

.detail-tabs :deep(.el-tab-pane) {
  height: 100%;
}

/* 页签内容包装器 */
.tab-content-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f8f9fa;
  border-radius: 8px;
  overflow: hidden;
}

/* 操作栏 - 固定在顶部 */
.action-bar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 20px;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
  flex-shrink: 0;
}

.requirement-input {
  margin-bottom: 15px;
}

.requirement-input :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.requirement-input :deep(.el-input__inner) {
  font-size: 14px;
  color: #333;
}

.action-buttons {
  display: flex;
  gap: 12px;
  justify-content: flex-start;
}

.action-buttons .el-button {
  font-size: 15px;
  font-weight: 600;
  padding: 12px 30px;
  border-radius: 8px;
  transition: all 0.3s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.action-buttons .el-button--primary {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  border: none;
}

.action-buttons .el-button--primary:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(79, 172, 254, 0.4);
}

.action-buttons .el-button--success {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  border: none;
}

.action-buttons .el-button--success:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(67, 233, 123, 0.4);
}

/* 内容区域 - 可滚动 */
.content-area {
  flex: 1;
  overflow-y: auto;
  padding: 25px;
  background: white;
  margin: 15px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

/* 编辑文本框样式 */
.edit-textarea :deep(.el-textarea__inner) {
  font-size: 15px;
  line-height: 1.8;
  border-radius: 6px;
  border: 2px solid #e4e7ed;
  transition: all 0.3s;
  padding: 15px;
}

.edit-textarea :deep(.el-textarea__inner):focus {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

/* 表单样式 */
.edit-form .el-form-item {
  margin-bottom: 22px;
}

.edit-form :deep(.el-form-item__label) {
  font-weight: 600;
  color: #333;
  font-size: 14px;
}

.edit-form :deep(.el-input__wrapper) {
  border-radius: 6px;
  border: 2px solid #e4e7ed;
  transition: all 0.3s;
  box-shadow: none;
}

.edit-form :deep(.el-input__wrapper):hover,
.edit-form :deep(.el-input__wrapper.is-focus) {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.edit-form :deep(.el-textarea__inner) {
  font-size: 14px;
  line-height: 1.6;
  padding: 12px;
}

/* 区块标题 */
.section-title {
  margin: 25px 0 15px 0;
  padding: 10px 15px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-radius: 6px;
  font-size: 16px;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.3);
}

/* 优化提示样式 */
:deep(.optimizing-message) {
  font-size: 16px;
  font-weight: 600;
  padding: 20px 30px !important;
  min-width: 400px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2) !important;
}

:deep(.optimizing-message .el-message__icon) {
  font-size: 24px;
}
</style>
