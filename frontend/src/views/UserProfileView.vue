<template>
  <div class="profile-container">
    <div class="profile-content">
      <!-- 用户信息卡片 -->
      <el-card class="user-info-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon :size="24"><User /></el-icon>
            <span>个人信息</span>
          </div>
        </template>
        <div class="user-info" v-if="userInfo">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="用户名">
              {{ userInfo.username }}
            </el-descriptions-item>
            <el-descriptions-item label="邮箱">
              {{ userInfo.email }}
            </el-descriptions-item>
            <el-descriptions-item label="账号状态">
              <el-tag :type="userInfo.is_active ? 'success' : 'danger'">
                {{ userInfo.is_active ? '正常' : '已禁用' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="注册时间">
              {{ userInfo.created_at }}
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-card>

      <!-- AI配置管理卡片 -->
      <el-card class="ai-config-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <div>
              <el-icon :size="24"><Setting /></el-icon>
              <span>AI模型配置</span>
            </div>
            <el-button type="primary" @click="showAddDialog = true">
              <el-icon><Plus /></el-icon>
              添加配置
            </el-button>
          </div>
        </template>

        <!-- 配置列表 -->
        <div v-if="configs.length === 0" class="empty-state">
          <el-empty description="暂无配置">
            <el-button type="primary" @click="showAddDialog = true">
              立即添加第一个配置
            </el-button>
          </el-empty>
        </div>

        <div v-else class="config-list">
          <div
            v-for="config in configs"
            :key="config.config_id"
            class="config-item"
            :class="{ active: config.is_active }"
          >
            <div class="config-info">
              <div class="config-header">
                <h3>{{ config.config_name || config.provider }}</h3>
                <el-tag v-if="config.is_active" type="success" effect="dark">
                  当前使用
                </el-tag>
              </div>
              <div class="config-details">
                <el-descriptions :column="2" size="small">
                  <el-descriptions-item label="提供商">
                    <el-tag :type="getProviderType(config.provider)">
                      {{ getProviderName(config.provider) }}
                    </el-tag>
                  </el-descriptions-item>
                  <el-descriptions-item label="模型">
                    {{ config.model_name }}
                  </el-descriptions-item>
                  <el-descriptions-item label="API Key">
                    {{ config.api_key_masked }}
                  </el-descriptions-item>
                  <el-descriptions-item label="创建时间">
                    {{ config.created_at }}
                  </el-descriptions-item>
                </el-descriptions>
              </div>
            </div>
            <div class="config-actions">
              <el-button
                v-if="!config.is_active"
                type="primary"
                size="small"
                @click="handleActivate(config.config_id)"
              >
                激活
              </el-button>
              <el-button
                type="warning"
                size="small"
                @click="handleEdit(config)"
              >
                编辑
              </el-button>
              <el-button
                type="danger"
                size="small"
                @click="handleDelete(config.config_id)"
              >
                删除
              </el-button>
            </div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 添加/编辑配置对话框 -->
    <el-dialog
      v-model="showAddDialog"
      :title="isEdit ? '编辑配置' : '添加AI配置'"
      width="600px"
    >
      <el-form
        ref="configFormRef"
        :model="configForm"
        :rules="configRules"
        label-width="100px"
      >
        <el-form-item label="配置名称" prop="config_name">
          <el-input
            v-model="configForm.config_name"
            placeholder="例如：我的通义千问配置"
          />
        </el-form-item>

        <el-form-item label="提供商" prop="provider">
          <el-select
            v-model="configForm.provider"
            placeholder="请选择AI提供商"
            :disabled="isEdit"
            style="width: 100%"
          >
            <el-option label="阿里百炼（通义千问）" value="dashscope" />
            <el-option label="OpenAI" value="openai" />
            <el-option label="百度文心" value="wenxin" disabled />
          </el-select>
        </el-form-item>

        <el-form-item label="API Key" prop="api_key">
          <el-input
            v-model="configForm.api_key"
            type="password"
            placeholder="请输入API Key"
            show-password
          />
          <span class="form-tip">API Key将加密存储，请妥善保管</span>
        </el-form-item>

        <el-form-item label="模型名称" prop="model_name">
          <el-input
            v-model="configForm.model_name"
            placeholder="例如：qwen3-max-preview"
          />
          <span class="form-tip">
            常用模型：qwen3-max-preview（通义千问）、gpt-4（OpenAI）
          </span>
        </el-form-item>

        <el-form-item label="API地址">
          <el-input
            v-model="configForm.api_base_url"
            placeholder="可选，留空使用默认地址"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="info" @click="handleTestConfig" :loading="testing">
          测试配置
        </el-button>
        <el-button
          type="primary"
          @click="handleSaveConfig"
          :loading="saving"
        >
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { authAPI, aiConfigAPI } from '@/api'

// 用户信息
const userInfo = ref<any>(null)

// 配置列表
const configs = ref<any[]>([])

// 对话框状态
const showAddDialog = ref(false)
const isEdit = ref(false)
const editingConfigId = ref<number | null>(null)

// 表单
const configFormRef = ref<FormInstance>()
const configForm = reactive({
  config_name: '',
  provider: '',
  api_key: '',
  model_name: '',
  api_base_url: ''
})

// 加载状态
const saving = ref(false)
const testing = ref(false)

// 表单验证规则
const configRules: FormRules = {
  config_name: [
    { required: true, message: '请输入配置名称', trigger: 'blur' }
  ],
  provider: [
    { required: true, message: '请选择提供商', trigger: 'change' }
  ],
  api_key: [
    { required: true, message: '请输入API Key', trigger: 'blur' }
  ],
  model_name: [
    { required: true, message: '请输入模型名称', trigger: 'blur' }
  ]
}

// 获取提供商类型
const getProviderType = (provider: string) => {
  const types: Record<string, any> = {
    dashscope: 'primary',
    openai: 'success',
    wenxin: 'warning'
  }
  return types[provider] || 'info'
}

// 获取提供商名称
const getProviderName = (provider: string) => {
  const names: Record<string, string> = {
    dashscope: '阿里百炼',
    openai: 'OpenAI',
    wenxin: '百度文心'
  }
  return names[provider] || provider
}

// 加载用户信息
const loadUserInfo = async () => {
  try {
    userInfo.value = await authAPI.getCurrentUser()
  } catch (error) {
    console.error('加载用户信息失败:', error)
  }
}

// 加载配置列表
const loadConfigs = async () => {
  try {
    configs.value = await aiConfigAPI.getConfigs()
  } catch (error) {
    console.error('加载配置失败:', error)
    ElMessage.error('加载配置失败')
  }
}

// 激活配置
const handleActivate = async (configId: number) => {
  try {
    await aiConfigAPI.activateConfig(configId)
    ElMessage.success('配置已激活')
    await loadConfigs()
  } catch (error: any) {
    console.error('激活失败:', error)
    ElMessage.error(error.response?.data?.detail || '激活失败')
  }
}

// 编辑配置
const handleEdit = (config: any) => {
  isEdit.value = true
  editingConfigId.value = config.config_id
  configForm.config_name = config.config_name || ''
  configForm.provider = config.provider
  configForm.api_key = ''  // 不显示原有的API Key
  configForm.model_name = config.model_name
  configForm.api_base_url = config.api_base_url || ''
  showAddDialog.value = true
}

// 删除配置
const handleDelete = async (configId: number) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这个配置吗？删除后无法恢复。',
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    await aiConfigAPI.deleteConfig(configId)
    ElMessage.success('配置已删除')
    await loadConfigs()
  } catch (error: any) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error(error.response?.data?.detail || '删除失败')
    }
  }
}

// 测试配置
const handleTestConfig = async () => {
  if (!configFormRef.value) return

  await configFormRef.value.validate(async (valid) => {
    if (!valid) return

    testing.value = true
    try {
      const result = await aiConfigAPI.testConfig({
        provider: configForm.provider,
        api_key: configForm.api_key,
        model_name: configForm.model_name,
        api_base_url: configForm.api_base_url || undefined
      })

      if (result.success) {
        ElMessage.success('配置测试通过！')
      } else {
        ElMessage.error(`测试失败：${result.message}`)
      }
    } catch (error: any) {
      console.error('测试失败:', error)
      ElMessage.error(error.response?.data?.detail || '测试失败')
    } finally {
      testing.value = false
    }
  })
}

// 保存配置
const handleSaveConfig = async () => {
  if (!configFormRef.value) return

  await configFormRef.value.validate(async (valid) => {
    if (!valid) return

    saving.value = true
    try {
      if (isEdit.value && editingConfigId.value) {
        // 更新配置
        const updateData: any = {
          model_name: configForm.model_name,
          config_name: configForm.config_name
        }
        if (configForm.api_key) {
          updateData.api_key = configForm.api_key
        }
        if (configForm.api_base_url) {
          updateData.api_base_url = configForm.api_base_url
        }
        await aiConfigAPI.updateConfig(editingConfigId.value, updateData)
        ElMessage.success('配置已更新')
      } else {
        // 创建新配置
        await aiConfigAPI.createConfig({
          provider: configForm.provider,
          api_key: configForm.api_key,
          model_name: configForm.model_name,
          config_name: configForm.config_name,
          api_base_url: configForm.api_base_url || undefined
        })
        ElMessage.success('配置已创建')
      }

      showAddDialog.value = false
      resetForm()
      await loadConfigs()
    } catch (error: any) {
      console.error('保存失败:', error)
      ElMessage.error(error.response?.data?.detail || '保存失败')
    } finally {
      saving.value = false
    }
  })
}

// 重置表单
const resetForm = () => {
  isEdit.value = false
  editingConfigId.value = null
  configForm.config_name = ''
  configForm.provider = ''
  configForm.api_key = ''
  configForm.model_name = ''
  configForm.api_base_url = ''
  configFormRef.value?.clearValidate()
}

// 组件挂载时加载数据
onMounted(() => {
  loadUserInfo()
  loadConfigs()
})
</script>

<style scoped>
.profile-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 20px;
}

.profile-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 18px;
  font-weight: 600;
}

.card-header > div {
  display: flex;
  align-items: center;
  gap: 8px;
}

.card-header span {
  margin-left: 8px;
}

.user-info-card,
.ai-config-card {
  border-radius: 12px;
}

.config-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.config-item {
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  padding: 20px;
  transition: all 0.3s;
  background: white;
}

.config-item.active {
  border-color: #67c23a;
  background: #f0f9ff;
}

.config-item:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.config-info {
  margin-bottom: 16px;
}

.config-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.config-header h3 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.config-details {
  margin-top: 12px;
}

.config-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
}

.empty-state {
  padding: 40px 0;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  display: block;
  margin-top: 4px;
}
</style>

