<template>
  <div class="admin-config animate-fade-in">
    <div class="glass flex-container" v-loading="loading">
      <header class="card-header border-bottom flex-header">
        <div>
          <h3>系统 AI 预警参数设置</h3>
          <p class="sub-text">设置消费人群分析（K-Means）与异常行为检测（Isolation Forest）的关键阈值。修改后将影响预警生成的灵敏度。</p>
        </div>
        <el-button type="warning" plain round @click="fetchConfigs" :icon="Refresh">刷新数据</el-button>
      </header>

      <div class="config-wrapper">
        <div v-if="configs.length > 0">
          <!-- 核心算法参数 -->
          <div class="section-container">
            <h4 class="section-title"><el-icon><Cpu /></el-icon> AI 算法核心参数</h4>
            <div class="config-grid">
              <div v-for="item in algorithmConfigs" :key="item.id" class="config-item-card glass">
                <div class="item-header">
                  <span class="label-title">{{ (item.description && item.description.includes('：')) ? item.description.split('：')[0] : (item.key || '未知参数') }}</span>
                  <el-tag size="small" :type="item.key.includes('SCHEDULE') ? 'warning' : 'success'">
                    {{ item.key.includes('SCHEDULE') ? '自动化调度' : '算法参数' }}
                  </el-tag>
                </div>
                <p class="item-desc">{{ (item.description && item.description.includes('：')) ? item.description.split('：')[1] : (item.description || '无详细描述信息') }}</p>
                <div class="input-action-group">
                  <el-input v-model="item.value" class="modern-input">
                    <template #prefix><span class="prefix">VAL</span></template>
                  </el-input>
                  <el-button type="primary" @click="handleSave(item)" round>保存</el-button>
                </div>
              </div>
            </div>
          </div>

          <!-- 自动化任务计划 -->
          <div class="section-container">
            <h4 class="section-title"><el-icon><Calendar /></el-icon> 自动化执行计划</h4>
            <div class="config-grid">
              <div v-for="item in scheduleConfigs" :key="item.id" class="config-item-card glass schedule-card">
                <div class="item-header">
                  <span class="label-title">{{ item.description.split('：')[0] || item.key }}</span>
                  <el-tag size="small" type="success" class="key-tag" round>SCHEDULE</el-tag>
                </div>
                <p class="item-desc">{{ item.description.split('：')[1] || '无描述信息' }}</p>
                <div class="input-action-group">
                  <el-input v-model="item.value" class="modern-input">
                    <template #prefix><el-icon><Timer /></el-icon></template>
                  </el-input>
                  <el-button type="primary" @click="handleSave(item)" round>保存修改</el-button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <el-empty v-else-if="!loading" description="尚未初始化 AI 参数。请运行后台初始化脚本或手动录入。">
          <el-button type="primary" round @click="fetchConfigs">重试加载</el-button>
        </el-empty>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { adminApi } from '@/api/admin'
import { ElMessage } from 'element-plus'
import { Cpu, Calendar, Timer, Refresh } from '@element-plus/icons-vue'

const configs = ref([])
const loading = ref(false)

// 分离算法参数与调度参数
const algorithmConfigs = computed(() => 
  configs.value.filter(c => !c.key.startsWith('SCHEDULE_'))
)
const scheduleConfigs = computed(() => 
  configs.value.filter(c => c.key.startsWith('SCHEDULE_'))
)

const fetchConfigs = async () => {
  loading.value = true
  try {
    const res = await adminApi.getConfigs()
    configs.value = res.data
  } catch (err) {
    ElMessage.error('获取配置失败')
  } finally {
    loading.value = false
  }
}

const handleSave = async (item) => {
  try {
    await adminApi.updateConfig(item.id, { value: item.value })
    ElMessage({
      message: `[${item.key}] 更新成功，配置已实时生效`,
      type: 'success',
      plain: true
    })
  } catch (err) {
    ElMessage.error('保存失败')
  }
}

onMounted(() => fetchConfigs())
</script>

<style scoped>
.admin-config {
  height: calc(100vh - 120px);
}

.flex-container {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.flex-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 32px;
  border-bottom: 1px solid rgba(0,0,0,0.05);
}

.sub-text {
  color: var(--text-secondary);
  font-size: 0.9rem;
  margin-top: 4px;
}

.config-wrapper {
  flex: 1;
  padding: 32px;
  overflow-y: auto;
}

.section-container {
  margin-bottom: 48px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 1.2rem;
  margin-bottom: 24px;
  color: var(--text-primary);
  opacity: 0.9;
}

.config-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 24px;
}

.config-item-card {
  padding: 24px;
  border: 1px solid rgba(0,0,0,0.04);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  flex-direction: column;
}

.config-item-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 32px rgba(0,0,0,0.08);
  border-color: var(--primary-neon);
}

.item-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.label-title {
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--text-primary);
}

.key-tag {
  font-family: monospace;
  font-size: 0.75rem;
}

.item-desc {
  font-size: 0.88rem;
  color: var(--text-secondary);
  line-height: 1.6;
  margin-bottom: 20px;
  flex: 1;
}

.input-action-group {
  display: flex;
  gap: 12px;
}

.modern-input {
  flex: 1;
}

:deep(.modern-input .el-input__wrapper) {
  background: rgba(255, 255, 255, 0.8) !important;
  border-radius: 12px;
  box-shadow: none !important;
  border: 1px solid rgba(0,0,0,0.08);
}

:deep(.modern-input .el-input__wrapper.is-focus) {
  border-color: var(--primary-neon);
}

.prefix {
  font-size: 0.75rem;
  font-weight: 800;
  color: #999;
}

.schedule-card {
  border-left: 4px solid var(--primary-neon);
}
</style>
