<template>
  <div class="animate-fade-in">
    <div class="stats-row">
      <div class="stats-card primary">
        <div class="card-content">
          <div class="card-icon-box">
            <WalletIcon :size="24" />
          </div>
          <span class="label">当前可用余额</span>
          <h2 class="value">¥ {{ dashboardData.balance.toFixed(2) }}</h2>
        </div>
        <div class="card-action">
          <el-button size="small" round class="action-btn" @click="showRecharge = true">极速充值</el-button>
        </div>
      </div>

      <div class="stats-card glass">
        <div class="card-icon-box" style="background: rgba(255, 59, 48, 0.1); color: var(--danger-neon);">
          <BrainCircuitIcon :size="24" />
        </div>
        <div>
          <span class="label">本月支出预测 (AI)</span>
          <h2 class="value" style="color: var(--danger-neon);">
            ¥ {{ dashboardData.aiPrediction ?? '计算中...' }}
          </h2>
        </div>
      </div>

      <div class="stats-card glass">
        <div class="card-icon-box" style="background: rgba(0, 122, 255, 0.1); color: var(--primary-neon);">
          <CreditCardIcon :size="24" />
        </div>
        <div>
          <span class="label">今日累计花销</span>
          <h2 class="value">¥ {{ dashboardData.stats.today.toFixed(2) }}</h2>
          <span class="sub-label">本月: ¥{{ dashboardData.stats.month.toFixed(2) }}</span>
        </div>
      </div>

      <div class="stats-card glass">
        <div class="card-icon-box" style="background: rgba(170, 59, 255, 0.1); color: var(--accent, #aa3bff);">
          <UserCircleIcon :size="24" />
        </div>
        <div>
          <span class="label">消费风格画像</span>
          <h2 class="value" style="color: #6b46c1;">{{ dashboardData.profileName ?? '分析中...' }}</h2>
        </div>
      </div>
    </div>

    <div class="security-row">
      <div class="security-card glass">
        <div>
          <span class="security-label">账户安全</span>
          <h3>修改登录密码</h3>
          <p>建议定期更换密码，保护你的学生账户安全。</p>
        </div>
        <el-button type="primary" round @click="showPasswordModal = true">修改密码</el-button>
      </div>
    </div>

    <div class="visual-row">
      <div class="chart-card glass pie-section">
        <div class="card-header">
          <h3>高频消费分类展示</h3>
          <el-tag size="small" type="info" round>近30日</el-tag>
        </div>
        <div class="chart-box">
          <div ref="pieChartRef" class="echarts-container"></div>
          <div class="chart-center-info">
            <span class="center-label">主要支出</span>
            <span class="center-value">{{ mainCategory }}</span>
          </div>
        </div>
        <div class="category-legend">
          <div v-for="item in dashboardData.charts.pie" :key="item.consume_type" class="legend-item">
            <span class="dot" :style="{ backgroundColor: getCategoryColor(item.consume_type) }"></span>
            <span class="name">{{ item.consume_type }}</span>
            <span class="amount">¥{{ Number(item.value).toFixed(1) }}</span>
          </div>
        </div>
      </div>

      <div class="chart-card glass main-chart">
        <div class="card-header">
          <h3>最近 30 日消费趋势</h3>
          <div class="header-right">
            <span class="avg-label">平均每日: ¥{{ dashboardData.stats.daily_avg.toFixed(1) }}</span>
          </div>
        </div>
        <div ref="lineChartRef" class="echarts-container"></div>
      </div>
    </div>

    <el-dialog v-model="showRecharge" title="账户充值" width="400px" custom-class="glass">
      <div style="display: flex; justify-content: center; padding: 20px 0;">
        <el-input-number v-model="rechargeAmount" :min="10" :max="5000" :step="100" size="large" />
      </div>
      <template #footer>
        <el-button @click="showRecharge = false">取消</el-button>
        <el-button type="primary" :loading="recharging" @click="handleRecharge">确定充值</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="showPasswordModal" title="修改密码" width="420px" custom-class="glass">
      <el-form :model="passwordForm" label-position="top">
        <el-form-item label="新密码">
          <el-input
            v-model="passwordForm.password"
            type="password"
            placeholder="请输入新密码，至少 6 位"
            show-password
          />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input
            v-model="passwordForm.confirmPassword"
            type="password"
            placeholder="请再次输入新密码"
            show-password
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showPasswordModal = false">取消</el-button>
        <el-button type="primary" :loading="changingPassword" @click="handleChangePassword">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, nextTick, onMounted, onBeforeUnmount, watch } from 'vue'
import { Wallet as WalletIcon, BrainCircuit as BrainCircuitIcon, CreditCard as CreditCardIcon, UserCircle as UserCircleIcon } from 'lucide-vue-next'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { studentApi } from '@/api/student'

const showRecharge = ref(false)
const showPasswordModal = ref(false)
const rechargeAmount = ref(500)
const recharging = ref(false)
const changingPassword = ref(false)

const dashboardData = reactive({
  balance: 0,
  stats: { today: 0, week: 0, month: 0, daily_avg: 0 },
  charts: { line: [], pie: [] },
  aiPrediction: null,
  profileName: null
})

const passwordForm = reactive({
  password: '',
  confirmPassword: ''
})

const lineChartRef = ref(null)
const pieChartRef = ref(null)
let lineChartInstance = null
let pieChartInstance = null

const mainCategory = computed(() => {
  if (dashboardData.charts.pie.length === 0) return '暂无'
  const maxItem = dashboardData.charts.pie.reduce((prev, current) =>
    Number(prev.value) > Number(current.value) ? prev : current
  )
  return maxItem.consume_type
})

const categoryColorMap = {
  餐饮: '#007AFF',
  购物: '#FF9500',
  生活服务: '#34C759',
  学习: '#5856D6',
  医疗: '#FF3B30',
  交通: '#AF52DE',
  其他: '#8E8E93'
}

const getCategoryColor = (type) => categoryColorMap[type] || '#8E8E93'

const renderCharts = () => {
  if (!pieChartRef.value || !lineChartRef.value) return

  if (!pieChartInstance) pieChartInstance = echarts.init(pieChartRef.value)
  pieChartInstance.setOption({
    tooltip: { trigger: 'item' },
    series: [{
      type: 'pie',
      radius: ['70%', '90%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 10, borderColor: '#fff', borderWidth: 4 },
      label: { show: false },
      data: dashboardData.charts.pie.map((item) => ({
        name: item.consume_type,
        value: Number(item.value),
        itemStyle: { color: getCategoryColor(item.consume_type) }
      }))
    }]
  })

  if (!lineChartInstance) lineChartInstance = echarts.init(lineChartRef.value)
  const dates = dashboardData.charts.line.map((item) => String(item.date || '').substring(5))
  const values = dashboardData.charts.line.map((item) => Number(item.total))

  lineChartInstance.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { color: '#86868b', fontSize: 11 }
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#86868b' }
    },
    series: [{
      data: values,
      type: 'line',
      smooth: 0.4,
      symbol: 'circle',
      symbolSize: 8,
      itemStyle: { color: '#007AFF', borderWidth: 3, borderColor: '#fff' },
      lineStyle: { width: 4, color: '#007AFF' },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(0, 122, 255, 0.2)' },
          { offset: 1, color: 'rgba(0, 122, 255, 0)' }
        ])
      }
    }]
  })
}

const handleResize = () => {
  pieChartInstance?.resize()
  lineChartInstance?.resize()
}

const fetchData = async () => {
  try {
    const res = (await studentApi.getDashboard()).data
    dashboardData.balance = Number(res.balance ?? 0)
    dashboardData.stats = {
      today: Number(res.stats?.today ?? 0),
      week: Number(res.stats?.week ?? 0),
      month: Number(res.stats?.month ?? 0),
      daily_avg: Number(res.stats?.daily_avg ?? 0)
    }
    dashboardData.charts = {
      line: Array.isArray(res.charts?.line) ? res.charts.line : [],
      pie: Array.isArray(res.charts?.pie) ? res.charts.pie : []
    }
    dashboardData.aiPrediction = res.ai?.predicted_balance != null ? Number(res.ai.predicted_balance).toFixed(2) : null
    dashboardData.profileName = res.ai?.profile_name || null
    await nextTick()
    renderCharts()
  } catch (error) {
    console.error('Failed to load student dashboard:', error)
    ElMessage.error('数据加载失败，请检查网络或重新登录')
  }
}

const handleRecharge = async () => {
  recharging.value = true
  try {
    await studentApi.recharge(rechargeAmount.value)
    ElMessage.success('充值成功')
    showRecharge.value = false
    await fetchData()
  } catch (error) {
    ElMessage.error('充值失败')
  } finally {
    recharging.value = false
  }
}

const resetPasswordForm = () => {
  passwordForm.password = ''
  passwordForm.confirmPassword = ''
}

const handleChangePassword = async () => {
  if (!passwordForm.password || passwordForm.password.length < 6) {
    ElMessage.warning('新密码至少需要 6 位')
    return
  }

  if (passwordForm.password !== passwordForm.confirmPassword) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }

  changingPassword.value = true
  try {
    await studentApi.changePassword(passwordForm.password)
    ElMessage.success('密码修改成功')
    showPasswordModal.value = false
    resetPasswordForm()
  } catch (error) {
    ElMessage.error('密码修改失败，请稍后重试')
  } finally {
    changingPassword.value = false
  }
}

watch(showPasswordModal, (visible) => {
  if (!visible) resetPasswordForm()
})

onMounted(() => {
  fetchData()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  pieChartInstance?.dispose()
  lineChartInstance?.dispose()
})
</script>

<style scoped>
.visual-row {
  align-items: stretch;
}

.security-row {
  margin: 0 0 32px;
}

.security-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 28px;
}

.security-label {
  display: inline-block;
  margin-bottom: 8px;
  color: var(--text-secondary);
  font-size: 0.85rem;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.security-card h3 {
  margin: 0 0 8px;
  font-size: 1.15rem;
  color: var(--text-primary);
}

.security-card p {
  margin: 0;
  color: var(--text-secondary);
  font-size: 0.95rem;
}

.card-action {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.chart-card {
  min-height: 520px;
}

.chart-box {
  height: 220px;
  position: relative;
  margin-bottom: 1.5rem;
}

.echarts-container {
  width: 100%;
  height: 100%;
}

.chart-center-info {
  position: absolute;
  top: 52%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  pointer-events: none;
}

.center-label {
  font-size: 0.75rem;
  color: #86868b;
  display: block;
}

.center-value {
  font-size: 1.1rem;
  font-weight: 700;
  color: #1d1d1f;
}

.main-chart .echarts-container {
  min-height: 380px;
}

.category-legend {
  display: grid;
  gap: 12px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 0.95rem;
}

.legend-item .name {
  flex: 1;
  color: var(--text-primary);
}

.legend-item .amount {
  font-weight: 600;
  color: var(--text-secondary);
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

@media (max-width: 1200px) {
  .chart-card {
    min-height: auto;
  }

  .main-chart .echarts-container {
    min-height: 320px;
  }
}

@media (max-width: 768px) {
  .security-card {
    flex-direction: column;
    align-items: flex-start;
  }

  .card-action {
    flex-direction: column;
    align-items: flex-start;
  }

  .chart-box {
    height: 200px;
  }

  .main-chart .echarts-container {
    min-height: 280px;
  }
}
</style>
