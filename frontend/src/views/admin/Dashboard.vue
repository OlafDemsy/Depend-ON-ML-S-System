<template>
  <div class="admin-dashboard animate-fade-in">
    <div class="stats-row custom-four-cols">
      <!-- 全校走水 -->
      <div class="glass stats-card primary">
        <div class="card-icon"><Activity :size="24" /></div>
        <div class="card-info">
          <span class="label">近30日全校消费统计</span>
          <span class="value">￥{{ parseFloat(dashboardData.totalSchoolSpend).toLocaleString() }}</span>
        </div>
      </div>

      <!-- 产生的预警数 -->
      <div class="glass stats-card">
        <div class="card-icon" style="color: #5856d6;"><Siren :size="24" /></div>
        <div class="card-info">
          <span class="label">累计产生异常预警数</span>
          <span class="value">{{ dashboardData.anomalyAudit.total }} 条</span>
        </div>
      </div>

      <!-- 封闭环路数 -->
      <div class="glass stats-card">
        <div class="card-icon" style="color: #34c759;"><CheckCircle :size="24" /></div>
        <div class="card-info">
          <span class="label">基层教师已处理预警</span>
          <span class="value">{{ dashboardData.anomalyAudit.processed }} 条</span>
        </div>
        <span style="margin-left:auto; font-size: 0.85rem; color: #34c759">完成率: {{ auditRate }}%</span>
      </div>

      <!-- 积压危机处理 -->
      <div class="glass stats-card">
        <div class="card-icon" style="color: #ff9500;"><AlertTriangle :size="24" /></div>
        <div class="card-info">
          <span class="label">待处理异常积压</span>
          <span class="value" style="color: #ff9500">{{ dashboardData.anomalyAudit.unprocessed }} 条</span>
        </div>
      </div>
    </div>

    <!-- AI 引擎手动干预面板 -->
    <div class="glass ai-control-panel animate-fade-in-up">
      <div class="panel-header">
        <div class="title-with-icon">
          <Cpu :size="24" class="neon-icon" />
          <h3>AI 引擎手动干预中心</h3>
        </div>
        <p class="subtitle">调度算法手动执行，用于紧急补数或即时分析更新</p>
      </div>
      <div class="control-grid">
        <div class="control-item">
          <div class="item-info">
            <h4>每日流水链式同步</h4>
            <p>获取昨日一卡通流水 -> 消费汇总 -> 时序预算预测</p>
          </div>
          <el-button type="primary" :loading="triggeringType === 'daily'" @click="handleTriggerTask('daily')">
            执行链式任务
          </el-button>
        </div>
        <div class="control-item">
          <div class="item-info">
            <h4>K-Means 学生画像重构</h4>
            <p>基于近30天消费行为特征，重新对全校学生进行聚类画像归纳</p>
          </div>
          <el-button type="success" :loading="triggeringType === 'monthly'" @click="handleTriggerTask('monthly')">
            重构全校画像
          </el-button>
        </div>
        <div class="control-item">
          <div class="item-info">
            <h4>孤立森林异常检测</h4>
            <p>扫描近5个月行为流水，识别显著偏离常规的异常消费特征</p>
          </div>
          <el-button type="warning" :loading="triggeringType === 'yearly'" @click="handleTriggerTask('yearly')">
            执行深度扫描
          </el-button>
        </div>
      </div>
    </div>

    <!-- 任务执行历史反馈区 -->
    <div class="glass log-card animate-fade-in-up" style="margin-bottom: 24px;">
      <div class="card-header" style="display: flex; justify-content: space-between; align-items: center;">
        <div class="title-with-icon" style="margin-bottom: 0;">
          <History :size="20" class="neon-icon" />
          <h3 style="margin: 0;">最近任务状态反馈</h3>
        </div>
        <el-button link type="primary" @click="fetchLogs">刷新日志</el-button>
      </div>
      <div class="log-list">
        <div v-for="log in taskLogs" :key="log.id" class="log-item">
          <div class="log-meta">
            <span class="action-tag" :class="getActionClass(log.action)">{{ log.action }}</span>
            <span class="time">{{ new Date(log.created_at).toLocaleString() }}</span>
          </div>
          <p class="details">{{ log.details }}</p>
          <div class="operator">执行人: {{ log.operator }}</div>
        </div>
        <div v-if="taskLogs.length === 0" class="empty-logs">暂无最近任务记录</div>
      </div>
    </div>

    <!-- 图表矩阵区 -->
    <div class="visual-row">
      <section class="glass chart-card main-chart">
        <div class="card-header">
          <h3>全校消费金额周期趋势</h3>
        </div>
        <div ref="lineChartRef" class="echarts-container"></div>
      </section>

      <section class="glass chart-card">
        <div class="card-header">
          <h3>资金去向宏观画像</h3>
        </div>
        <div class="chart-box">
          <div ref="pieChartRef" class="echarts-container"></div>
          <div class="chart-center-info">
            <span class="center-label">主要结构</span>
            <span class="center-value">{{ mainConsumeType }}</span>
          </div>
        </div>
        <div class="chart-list">
          <div v-for="item in dashboardData.pieChart" :key="item.consume_type" class="list-item">
            <span class="dot" :style="{ background: getColor(item.consume_type) }"></span>
            <span class="name">{{ item.consume_type }}</span>
            <span class="amount">￥{{ item.value.toFixed(1) }}</span>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, reactive, computed, onBeforeUnmount } from 'vue'
import { Activity, Siren, CheckCircle, AlertTriangle, Cpu, History } from 'lucide-vue-next'
import * as echarts from 'echarts'
import { adminApi } from '@/api/admin'
import { ElMessage } from 'element-plus'

const triggeringType = ref('') // 'daily', 'monthly', 'yearly'
const taskLogs = ref([])
const dashboardData = reactive({
  totalSchoolSpend: 0,
  lineChart: [],
  pieChart: [],
  anomalyAudit: { total: 0, processed: 0, unprocessed: 0 }
})

const lineChartRef = ref(null)
const pieChartRef = ref(null)
let lineChartInstance = null
let pieChartInstance = null

const auditRate = computed(() => {
  const total = dashboardData.anomalyAudit.total
  if (total === 0) return 100
  return ((dashboardData.anomalyAudit.processed / total) * 100).toFixed(1)
})

const mainConsumeType = computed(() => {
  if (dashboardData.pieChart.length === 0) return '空载'
  const max = dashboardData.pieChart.reduce((prev, current) => (prev.value > current.value) ? prev : current)
  return max.consume_type
})

const getColor = (type) => {
  const map = {
    '饮食': '#007AFF',
    '餐饮': '#007AFF',
    '购物': '#FF9500',
    '娱乐': '#34C759',
    '学习': '#5856D6',
    '其他': '#8E8E93'
  }
  return map[type] || '#8E8E93'
}

const getActionClass = (action) => {
  if (action.includes('触发')) return 'tag-manual'
  if (action.includes('自动')) return 'tag-auto'
  return 'tag-default'
}

const fetchLogs = async () => {
  try {
    const res = await adminApi.getLogs()
    // 仅显示与AI或调度相关的日志
    taskLogs.value = res.data.filter(l => 
      l.action.includes('AI') || l.action.includes('任务') || l.action.includes('调度')
    ).slice(0, 5)
  } catch (err) {
    console.error('Logs fetch failed')
  }
}

const fetchData = async () => {
  try {
    const res = await adminApi.getDashboard()
    if (res.data) Object.assign(dashboardData, res.data)
    await fetchLogs()
    renderCharts()
  } catch (error) {
    ElMessage.error('无法同步总台链路引擎数据')
    ElMessage.error('无法获取看板数据')
  }
}

const handleTriggerTask = async (type) => {
  triggeringType.value = type
  try {
    const res = await adminApi.triggerTasks(type)
    ElMessage.success(res.data.message || '后台任务已触发')
    fetchData()
  } catch (err) {
    ElMessage.error('无法同步数据，后台引擎正忙或连接断开')
  } finally {
    triggeringType.value = ''
  }
}

const renderCharts = () => {
  if (!lineChartRef.value || !pieChartRef.value) return

  // Pie
  if (!pieChartInstance) pieChartInstance = echarts.init(pieChartRef.value)
  pieChartInstance.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: ￥{c} ({d}%)' },
    series: [{
      type: 'pie', radius: ['50%', '80%'], avoidLabelOverlap: false,
      itemStyle: { borderRadius: 12, borderColor: '#fff', borderWidth: 4 },
      label: { show: false },
      data: dashboardData.pieChart.map(i => ({
        name: i.consume_type, value: i.value, itemStyle: { color: getColor(i.consume_type) }
      }))
    }]
  })

  // Line
  if (!lineChartInstance) lineChartInstance = echarts.init(lineChartRef.value)
  const dates = dashboardData.lineChart.map(i => i.date.substring(5))
  const values = dashboardData.lineChart.map(i => i.total)
  
  lineChartInstance.setOption({
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(255, 255, 255, 0.9)', textStyle: { color: '#1d1d1f' } },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', boundaryGap: false, data: dates, axisLine: { lineStyle: { color: '#86868b' } }, axisTick: { show: false } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: '#f5f5f7' } }, axisLine: { show: false } },
    series: [{
      data: values, type: 'line', smooth: true, showSymbol: false,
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
.custom-four-cols {
  grid-template-columns: repeat(4, 1fr) !important;
  margin-bottom: 24px;
}

@media (max-width: 1200px) {
  .custom-four-cols {
    grid-template-columns: repeat(2, 1fr) !important;
  }
}
@media (max-width: 768px) {
  .custom-four-cols {
    grid-template-columns: 1fr !important;
  }
}

/* 饼图中心展示区域复用图表区 */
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
.center-label { font-size: 0.75rem; color: #86868b; display: block; }
.center-value { font-size: 1.1rem; font-weight: 700; color: #1d1d1f; }

.main-chart .echarts-container {
  min-height: 380px;
}

/* AI 控制面板样式 */
.ai-control-panel {
  padding: 2rem;
  margin-bottom: 24px;
}

/* 任务日志样式 */
.log-card {
  padding: 1.5rem;
  height: 100%;
}

.log-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  margin-top: 1rem;
}

.log-item {
  padding: 1rem;
  background: rgba(0,0,0,0.03);
  border-radius: 12px;
  border-left: 4px solid #007aff;
}

.log-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.action-tag {
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
}

.tag-manual { background: #e1f5fe; color: #0288d1; }
.tag-auto { background: #e8f5e9; color: #388e3c; }
.tag-default { background: #f5f5f5; color: #616161; }

.log-meta .time {
  font-size: 0.8rem;
  color: #86868b;
}

.details {
  font-size: 0.9rem;
  color: #1d1d1f;
  margin-bottom: 0.4rem;
  line-height: 1.4;
}

.operator {
  font-size: 0.75rem;
  color: #86868b;
  text-align: right;
}

.empty-logs {
  text-align: center;
  padding: 2rem;
  color: #86868b;
  font-size: 0.9rem;
}

.panel-header {
  margin-bottom: 2rem;
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  margin-bottom: 0.4rem;
}

.title-with-icon h3 {
  font-size: 1.25rem;
  font-weight: 700;
  margin: 0;
}

.neon-icon {
  color: #007aff;
}

.subtitle {
  color: #86868b;
  font-size: 0.9rem;
}

.control-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.5rem;
}

.control-item {
  background: rgba(0,0,0,0.02);
  padding: 1.5rem;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1.2rem;
}

.item-info h4 {
  font-size: 1rem;
  font-weight: 600;
  margin-bottom: 0.5rem;
}

.item-info p {
  font-size: 0.85rem;
  color: #86868b;
  line-height: 1.4;
}

@media (max-width: 992px) {
  .control-grid {
    grid-template-columns: 1fr;
  }
}
</style>
