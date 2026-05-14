<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import * as echarts from 'echarts'
import { Users, Calendar, Siren, ArrowRight, Shield, Lock } from 'lucide-vue-next'
import { ElMessage } from 'element-plus'
import { teacherApi } from '@/api/teacher'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()

const stats = ref({
  managedClasses: [],
  rolling_stats: [],
  summary: { totalManaged: 0, pendingAlerts: 0, timestamp: '' }
})
const selectedClass = ref(null)
const isLoading = ref(true)
const showPasswordModal = ref(false)
const changingPassword = ref(false)
const passwordForm = reactive({
  password: '',
  confirmPassword: ''
})

const chartRef = ref(null)
const detailChartRef = ref(null)
const mainChartInstance = ref(null)
const detailChartInstance = ref(null)

const selectedClassName = computed(() => selectedClass.value?.class_name || '班级消费看板')
const selectedClassTotal = computed(() => Number(selectedClass.value?.total_spend || 0))
const selectedClassAvg = computed(() => Number(selectedClass.value?.avg_monthly || 0))
const compactTop = ref(false)

const initMainChart = (data) => {
  if (!chartRef.value || !data?.length) return
  if (!mainChartInstance.value) {
    mainChartInstance.value = echarts.init(chartRef.value)
  }

  mainChartInstance.value.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '12%', containLabel: true },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: data.map((item) => item.date),
      axisLine: { lineStyle: { color: '#d8dbe2' } },
      axisLabel: { color: '#6b7280' }
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: 'rgba(0, 0, 0, 0.06)' } },
      axisLabel: { color: '#6b7280' }
    },
    series: [{
      name: '每日总额',
      type: 'line',
      smooth: true,
      data: data.map((item) => Number(item.total)),
      symbol: 'circle',
      symbolSize: 8,
      itemStyle: { color: '#2ecc71' },
      lineStyle: { width: 4, color: '#2ecc71' },
      areaStyle: { color: 'rgba(46, 204, 113, 0.10)' }
    }]
  })
}

const initDetailChart = (data) => {
  if (!detailChartRef.value || !data?.length) return
  if (!detailChartInstance.value) {
    detailChartInstance.value = echarts.init(detailChartRef.value)
  }

  detailChartInstance.value.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
    xAxis: {
      type: 'category',
      data: data.map((item) => item.date),
      axisLine: { lineStyle: { color: '#d8dbe2' } },
      axisLabel: { color: '#6b7280' }
    },
    yAxis: {
      type: 'value',
      splitLine: { lineStyle: { color: 'rgba(0, 0, 0, 0.06)' } },
      axisLabel: { color: '#6b7280' }
    },
    series: [{
      type: 'line',
      smooth: true,
      data: data.map((item) => Number(item.total)),
      symbol: 'circle',
      symbolSize: 7,
      itemStyle: { color: '#007AFF' },
      lineStyle: { width: 3, color: '#007AFF' },
      areaStyle: { color: 'rgba(0, 122, 255, 0.10)' }
    }]
  })
}

const selectClass = async (cls) => {
  selectedClass.value = cls
  await nextTick()
  initDetailChart(cls.rolling_stats)
}

const handleResize = () => {
  mainChartInstance.value?.resize()
  detailChartInstance.value?.resize()
}

const handleScroll = () => {
  compactTop.value = window.scrollY > 72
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
    await teacherApi.changePassword(passwordForm.password)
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

onMounted(async () => {
  try {
    const res = await teacherApi.getDashboard()
    stats.value = res.data

    if (auth.user && res.data.managedClasses) {
      auth.user.managed_classes = res.data.managedClasses.map((item) => ({
        class_id: item.class_id,
        class_name: item.class_name
      }))
      localStorage.setItem('user', JSON.stringify(auth.user))
    }

    await nextTick()
    initMainChart(res.data.rolling_stats || [])

    if (res.data.managedClasses?.length > 0) {
      await selectClass(res.data.managedClasses[0])
    }
  } catch (error) {
    console.error('获取老师看板数据失败', error)
  } finally {
    isLoading.value = false
  }

  window.addEventListener('resize', handleResize)
  window.addEventListener('scroll', handleScroll, { passive: true })
  handleScroll()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  window.removeEventListener('scroll', handleScroll)
  mainChartInstance.value?.dispose()
  detailChartInstance.value?.dispose()
})
</script>

<template>
  <div class="dashboard-view animate-fade-in" :class="{ 'compact-top': compactTop }">
    <div class="top-stack">
      <section class="hero-panel glass">
        <div class="hero-left">
          <p class="eyebrow">教师数据看板</p>
          <h1>{{ selectedClassName }}</h1>
          <p class="hero-desc">查看近 30 天消费趋势、班级汇总和预警状态</p>
          <div class="hero-meta">
            <span>数据更新于：{{ stats.summary.timestamp ? new Date(stats.summary.timestamp).toLocaleDateString() : '暂无' }}</span>
            <span class="meta-dot"></span>
            <span>当前班级数：{{ stats.summary.totalManaged }}</span>
          </div>
        </div>

        <div class="hero-stats">
          <div class="hero-stat">
            <span class="stat-label">管理班级</span>
            <strong>{{ stats.summary.totalManaged }}</strong>
          </div>
          <div class="hero-stat">
            <span class="stat-label">待处理预警</span>
            <strong class="danger">{{ stats.summary.pendingAlerts }}</strong>
          </div>
          <div class="hero-stat">
            <span class="stat-label">班级总额</span>
            <strong class="success">¥{{ selectedClassTotal.toLocaleString() }}</strong>
          </div>
          <div class="hero-stat">
            <span class="stat-label">班级日均</span>
            <strong class="accent">¥{{ selectedClassAvg.toFixed(2) }}</strong>
          </div>
        </div>
      </section>

      <section class="security-panel glass">
        <div class="security-copy">
          <div class="security-badge">
            <Shield :size="16" />
            <span>账户安全</span>
          </div>
          <h3>修改登录密码</h3>
          <p>建议定期更新密码，保护教师账号安全。</p>
        </div>
        <el-button type="primary" round @click="showPasswordModal = true">
          <Lock :size="16" style="margin-right: 8px" />
          修改密码
        </el-button>
      </section>
    </div>

    <section class="main-layout">
      <div class="class-cards">
        <div
          v-for="cls in stats.managedClasses"
          :key="cls.class_id"
          class="class-card glass"
          :class="{ active: selectedClass?.class_id === cls.class_id }"
          @click="selectClass(cls)"
        >
          <div class="class-card-head">
            <h3>{{ cls.class_name }}</h3>
            <ArrowRight :size="18" class="arrow" />
          </div>
          <div class="class-metrics">
            <div class="metric">
              <span class="label">30天总支出</span>
              <span class="value">¥{{ Number(cls.total_spend).toLocaleString() }}</span>
            </div>
            <div class="metric">
              <span class="label">日均金额</span>
              <span class="value">¥{{ Number(cls.avg_monthly).toFixed(2) }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="detail-column" v-if="selectedClass">
        <section class="detail-header glass">
          <div>
            <p class="detail-kicker">班级消费详情</p>
            <h2>{{ selectedClass.class_name }}</h2>
            <span>当前选中班级的消费趋势与日记录</span>
          </div>
          <div class="detail-badges">
            <div class="detail-badge">
              <span>30天总额</span>
              <strong>¥{{ selectedClassTotal.toLocaleString() }}</strong>
            </div>
            <div class="detail-badge">
              <span>日均金额</span>
              <strong>¥{{ selectedClassAvg.toFixed(2) }}</strong>
            </div>
          </div>
        </section>

        <section class="detail-chart-box glass">
          <div class="section-head">
            <h3>消费趋势走势（近 30 天）</h3>
          </div>
          <div ref="detailChartRef" class="detail-chart"></div>
        </section>

        <section class="daily-list glass">
          <div class="section-head">
            <h3>每日流水记录</h3>
          </div>
          <el-table :data="selectedClass.rolling_stats || []" stripe height="300">
            <el-table-column prop="date" label="日期" width="180" />
            <el-table-column label="当日总计">
              <template #default="scope">
                <span class="amount-cell">¥{{ Number(scope.row.total).toFixed(2) }}</span>
              </template>
            </el-table-column>
          </el-table>
        </section>
      </div>
    </section>

    <section class="global-trend glass">
      <div class="section-head">
        <h3>全班级消费趋势</h3>
      </div>
      <div ref="chartRef" class="main-chart"></div>
    </section>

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

<style scoped>
.dashboard-view {
  max-width: 1440px;
  margin: 0 auto;
  padding: 24px;
}

.top-stack {
  position: sticky;
  top: 16px;
  z-index: 20;
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 16px;
  padding-top: 2px;
  background: linear-gradient(to bottom, rgba(245, 245, 247, 0.9), rgba(245, 245, 247, 0.82));
  backdrop-filter: blur(10px);
}

.hero-panel {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(320px, 0.95fr);
  gap: 18px;
  padding: 22px 24px;
  margin-bottom: 0;
  align-items: stretch;
}

.hero-left {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
}

.eyebrow,
.detail-kicker {
  margin: 0 0 10px;
  color: #6b7280;
  font-size: 0.85rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.hero-left h1 {
  font-size: 1.95rem;
  line-height: 1.15;
  margin: 0 0 10px;
  color: var(--text-primary);
  word-break: break-word;
}

.hero-desc {
  color: var(--text-secondary);
  font-size: 0.98rem;
  margin-bottom: 16px;
}

.hero-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  color: #8a8f98;
  font-size: 0.9rem;
  flex-wrap: wrap;
}

.meta-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #c6c9d1;
}

.hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
}

.hero-stat {
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(0, 0, 0, 0.04);
  border-radius: 22px;
  padding: 16px 18px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 100px;
}

.hero-stat .stat-label {
  color: var(--text-secondary);
  font-size: 0.86rem;
  margin-bottom: 10px;
}

.hero-stat strong {
  font-size: 1.5rem;
  line-height: 1.1;
}

.danger { color: #ff3b30; }
.success { color: #34c759; }
.accent { color: #007aff; }

.security-panel {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 16px 24px;
  margin-bottom: 0;
}

.security-copy h3 {
  margin: 8px 0 8px;
  font-size: 1.2rem;
  color: var(--text-primary);
}

.security-copy p {
  margin: 0;
  color: var(--text-secondary);
}

.security-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 999px;
  background: rgba(0, 122, 255, 0.08);
  color: #007aff;
  font-size: 0.85rem;
  font-weight: 700;
}

.main-layout {
  display: grid;
  grid-template-columns: 332px minmax(0, 1fr);
  gap: 16px;
  margin-bottom: 20px;
  align-items: start;
}

.class-cards {
  display: flex;
  flex-direction: column;
  gap: 10px;
  position: sticky;
  top: 176px;
  align-self: start;
  max-height: calc(100vh - 196px);
  overflow: auto;
  padding-right: 4px;
}

.class-card {
  padding: 16px 18px;
  cursor: pointer;
  transition: all 0.25s ease;
  border: 1px solid transparent;
}

.class-card:hover {
  transform: translateY(-2px);
  border-color: rgba(0, 122, 255, 0.15);
}

.class-card.active {
  border-color: rgba(0, 122, 255, 0.35);
  background: rgba(0, 122, 255, 0.04);
}

.class-card-head,
.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.class-card-head h3,
.detail-header h2,
.section-head h3 {
  margin: 0;
  color: var(--text-primary);
}

.class-card-head h3 {
  font-size: 1.02rem;
  line-height: 1.35;
}

.arrow {
  color: #a0a6b3;
  flex-shrink: 0;
  transition: transform 0.2s ease;
}

.class-card.active .arrow {
  transform: translateX(4px);
  color: #007aff;
}

.class-metrics {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}

.metric {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.metric .label {
  color: var(--text-secondary);
  font-size: 0.82rem;
}

.metric .value {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
}

.detail-column {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-width: 0;
  padding-bottom: 8px;
}

.detail-header {
  padding: 20px 22px;
  align-items: center;
}

.detail-header h2 {
  font-size: 1.24rem;
  margin-bottom: 6px;
}

.detail-header span {
  color: var(--text-secondary);
  font-size: 0.92rem;
}

.detail-badges {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  min-width: 280px;
}

.detail-badge {
  background: rgba(255, 255, 255, 0.72);
  border-radius: 18px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.detail-badge span {
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.detail-badge strong {
  font-size: 1.2rem;
  color: #16a34a;
}

.detail-chart-box,
.daily-list,
.global-trend {
  padding: 20px 22px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.detail-chart {
  height: 300px;
}

.main-chart {
  width: 100%;
  height: 380px;
}

.compact-top .hero-panel {
  padding: 10px 16px;
  grid-template-columns: minmax(0, 1fr) minmax(260px, 0.78fr);
  gap: 12px;
}

.compact-top .hero-left h1 {
  font-size: 1.24rem;
  margin-bottom: 4px;
}

.compact-top .hero-desc {
  display: none;
}

.compact-top .hero-meta {
  font-size: 0.74rem;
  gap: 8px;
}

.compact-top .hero-stat {
  min-height: 66px;
  padding: 10px 12px;
  border-radius: 14px;
}

.compact-top .hero-stat strong {
  font-size: 0.96rem;
}

.compact-top .security-panel {
  padding: 10px 16px;
}

.compact-top .security-copy h3 {
  margin: 6px 0 4px;
  font-size: 0.92rem;
}

.compact-top .security-copy p {
  display: none;
}

.compact-top .security-badge {
  padding: 6px 10px;
  font-size: 0.78rem;
}

.compact-top .security-panel :deep(.el-button) {
  height: 36px;
  padding: 0 14px;
}

.compact-top .class-cards {
  top: 146px;
  max-height: calc(100vh - 166px);
}

.amount-cell {
  font-weight: 700;
  color: var(--text-primary);
}

:deep(.el-table) {
  background: transparent;
}

:deep(.el-table__inner-wrapper::before) {
  display: none;
}

@media (max-width: 1200px) {
  .top-stack {
    position: static;
    background: transparent;
    backdrop-filter: none;
    padding-top: 0;
  }

  .compact-top .hero-panel,
  .hero-panel,
  .main-layout {
    grid-template-columns: 1fr;
  }

  .class-cards {
    position: static;
    max-height: none;
    overflow: visible;
    padding-right: 0;
  }

  .compact-top .class-cards {
    top: auto;
    max-height: none;
  }

  .detail-badges {
    min-width: 0;
  }
}

@media (max-width: 768px) {
  .dashboard-view {
    padding: 16px;
  }

  .top-stack {
    top: 16px;
  }

  .hero-panel,
  .security-panel,
  .detail-header,
  .detail-chart-box,
  .daily-list,
  .global-trend {
    padding: 18px;
  }

  .hero-stats,
  .class-metrics,
  .detail-badges {
    grid-template-columns: 1fr;
  }

  .security-panel {
    flex-direction: column;
    align-items: flex-start;
  }

  .hero-left h1 {
    font-size: 1.7rem;
  }
}
</style>
