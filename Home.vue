<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import {
  Wallet,
  ShoppingBag,
  Joystick,
  Loader2,
  TrendingUp,
  PieChart as PieIcon,
  CreditCard
} from 'lucide-vue-next'
import * as echarts from 'echarts'

import { studentApi } from '../../api/service'
import StudentSidebar from '../../components/StudentSidebar.vue'
import UserIdentityCard from '../../components/UserIdentityCard.vue'

const isLoading = ref(true)
const fullData = ref(null)
const pieChartRef = ref(null)
const lineChartRef = ref(null)
let pieInstance = null
let lineInstance = null

const initCharts = () => {
  if (!fullData.value) return

  if (pieChartRef.value) {
    pieInstance?.dispose()
    pieInstance = echarts.init(pieChartRef.value)

    pieInstance.setOption({
      tooltip: { trigger: 'item', formatter: '{b}: ￥{c} ({d}%)' },
      series: [{
        type: 'pie',
        radius: ['50%', '80%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 12,
          borderColor: '#fff',
          borderWidth: 4
        },
        label: { show: false },
        data: fullData.value.consumptionData.map((item) => ({
          name: item.type,
          value: item.value,
          itemStyle: {
            color: item.type === '饮食' ? '#007AFF'
              : item.type === '购物' ? '#FF9500'
              : item.type === '娱乐' ? '#34C759'
              : '#8E8E93'
          }
        }))
      }]
    })
  }

  if (lineChartRef.value) {
    lineInstance?.dispose()
    lineInstance = echarts.init(lineChartRef.value)

    lineInstance.setOption({
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255, 255, 255, 0.9)',
        textStyle: { color: '#1d1d1f' }
      },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: {
        type: 'category',
        boundaryGap: false,
        data: fullData.value.trendData.map((item) => item.day),
        axisLine: { lineStyle: { color: '#86868b' } },
        axisTick: { show: false }
      },
      yAxis: {
        type: 'value',
        splitLine: { lineStyle: { color: '#f5f5f7' } },
        axisLine: { show: false }
      },
      series: [{
        data: fullData.value.trendData.map((item) => item.amount),
        type: 'line',
        smooth: true,
        showSymbol: false,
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
}

const fetchMyProfile = async () => {
  isLoading.value = true
  try {
    fullData.value = await studentApi.getMyProfile()
    setTimeout(initCharts, 80)
  } catch (error) {
    console.error('Failed to fetch my profile:', error)
  } finally {
    isLoading.value = false
  }
}

const handleResize = () => {
  pieInstance?.resize()
  lineInstance?.resize()
}

onMounted(() => {
  fetchMyProfile()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  pieInstance?.dispose()
  lineInstance?.dispose()
})
</script>

<template>
  <div class="app-container">
    <StudentSidebar />

    <main class="main-content">
      <header class="page-header">
        <div class="header-left">
          <h1>个人中心</h1>
          <UserIdentityCard type="banner" />
        </div>
      </header>

      <div v-if="isLoading" class="loading-state">
        <Loader2 class="spin-icon" :size="32" />
        <p>正在同步您的最新消费数据...</p>
      </div>

      <div v-else-if="!fullData" class="empty-dashboard animate-fade-in">
        <div class="glass empty-card">
          <ShoppingBag :size="64" class="empty-icon" />
          <h2>暂无消费数据</h2>
          <p>您的账号已成功激活！当您在校园内产生第一笔一卡通消费后，这里将自动生成您的财务画像与预算分析。</p>
          <div class="hint-box">
             <CreditCard :size="16" />
             <span>提示：后台同步程序通常在每日凌晨自动更新前一天的流水。</span>
          </div>
        </div>
      </div>

      <div v-else class="dashboard-grid">
        <div class="stats-row">
          <div class="glass stats-card primary">
            <div class="card-icon"><TrendingUp :size="24" /></div>
            <div class="card-info">
              <span class="label">本月累计支出</span>
              <span class="value">￥{{ fullData.student.total_monthly.toFixed(2) }}</span>
            </div>
          </div>
          <div class="glass stats-card">
            <div class="card-icon"><CreditCard :size="24" /></div>
            <div class="card-info">
              <span class="label">单笔最大支出</span>
              <span class="value">￥{{ fullData.maxSingle.toFixed(2) }}</span>
            </div>
          </div>
          <div class="glass stats-card">
            <div class="card-icon"><PieIcon :size="24" /></div>
            <div class="card-info">
              <span class="label">当前预算进度</span>
              <span class="value">适中</span>
            </div>
          </div>
        </div>

        <div class="visual-row">
          <section class="glass chart-card">
            <div class="card-header">
              <h3>支出结构分析</h3>
            </div>
            <div class="chart-box">
              <div ref="pieChartRef" class="echarts-container"></div>
              <div class="chart-center-info">
                <span class="center-label">主要支出</span>
                <span class="center-value">{{ fullData.consumptionData[0]?.type || '饮食' }}</span>
              </div>
            </div>
            <div class="chart-list">
              <div v-for="item in fullData.consumptionData" :key="item.type" class="list-item">
                <span class="dot" :style="{ background: item.type === '饮食' ? '#007AFF' : item.type === '购物' ? '#FF9500' : item.type === '娱乐' ? '#34C759' : '#8E8E93' }"></span>
                <span class="name">{{ item.type }}</span>
                <span class="amount">￥{{ item.value.toFixed(1) }}</span>
              </div>
            </div>
          </section>

          <section class="glass chart-card main-chart">
            <div class="card-header">
              <h3>近15日消费走势</h3>
            </div>
            <div ref="lineChartRef" class="echarts-container"></div>
          </section>
        </div>

        <section class="glass transactions-card">
          <div class="card-header">
            <h3>近期消费明细</h3>
            <button class="view-all" @click="$router.push('/student/transactions')">查看全部</button>
          </div>
          <div class="transaction-list">
            <div v-for="item in fullData.behaviors.slice(0, 5)" :key="item.id" class="t-item">
              <div class="t-icon">
                <ShoppingBag v-if="item.category === '购物'" :size="20" />
                <Joystick v-else-if="item.category === '娱乐'" :size="20" />
                <Wallet v-else :size="20" />
              </div>
              <div class="t-main">
                <span class="t-title">{{ item.location }}</span>
                <span class="t-time">{{ new Date(item.timestamp).toLocaleString() }}</span>
              </div>
              <span class="t-amount">-￥{{ parseFloat(item.amount).toFixed(2) }}</span>
            </div>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>

<style scoped>
.app-container {
  display: flex;
  min-height: 100vh;
  background-color: #FBFBFD;
}

.main-content {
  flex: 1;
  padding: 40px 60px;
  max-width: 1400px;
  margin: 0 auto;
}

.empty-dashboard {
  height: calc(100vh - 250px);
  display: flex;
  align-items: center;
  justify-content: center;
}

.empty-card {
  max-width: 500px;
  padding: 4rem;
  border-radius: 40px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1.5rem;
}

.empty-icon {
  color: #d2d2d7;
  margin-bottom: 0.5rem;
}

.empty-card h2 {
  font-size: 1.75rem;
  font-weight: 700;
  color: #1d1d1f;
}

.empty-card p {
  color: #86868b;
  line-height: 1.6;
  font-size: 1rem;
}

.hint-box {
  margin-top: 1rem;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0.75rem 1.25rem;
  background: rgba(0,0,0,0.02);
  border-radius: 12px;
  font-size: 0.85rem;
  color: #86868b;
}

.dashboard-grid {
  display: flex;
  flex-direction: column;
  gap: 2rem;
  animation: slideUp 0.6s var(--ease-damping);
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1.5rem;
}

.stats-card {
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 2rem;
  border-radius: 28px;
}

.stats-card.primary {
  background: linear-gradient(135deg, #007AFF, #00C7BE);
  color: white;
}

.stats-card.primary .card-icon { background: rgba(255, 255, 255, 0.2); color: white; }
.stats-card.primary .label { color: rgba(255, 255, 255, 0.8); }
.stats-card.primary .value { color: white; }

.card-icon {
  width: 56px;
  height: 56px;
  border-radius: 18px;
  background: white;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #007AFF;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.card-info {
  display: flex;
  flex-direction: column;
}

.card-info .label { font-size: 0.9rem; color: #86868b; margin-bottom: 0.25rem; }
.card-info .value { font-size: 1.75rem; font-weight: 700; color: #1d1d1f; letter-spacing: -0.02em; }

.visual-row {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 1.5rem;
}

.chart-card {
  padding: 2rem;
  border-radius: 32px;
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.card-header h3 { font-size: 1.1rem; font-weight: 700; color: #1d1d1f; }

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

.chart-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.list-item {
  display: flex;
  align-items: center;
  padding: 0.75rem 1rem;
  background: rgba(0,0,0,0.02);
  border-radius: 12px;
  font-size: 0.9rem;
}

.list-item .dot { width: 8px; height: 8px; border-radius: 2px; margin-right: 12px; }
.list-item .name { flex: 1; color: #424245; }
.list-item .amount { font-weight: 600; color: #1d1d1f; }

.transactions-card {
  padding: 2rem;
  border-radius: 32px;
}

.view-all {
  background: none;
  border: none;
  color: #007AFF;
  font-weight: 600;
  cursor: pointer;
  font-size: 0.9rem;
}

.transaction-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.t-item {
  display: flex;
  align-items: center;
  padding: 1.25rem;
  background: white;
  border-radius: 20px;
  transition: all 0.3s;
}

.t-item:hover { transform: scale(1.01); box-shadow: 0 4px 12px rgba(0,0,0,0.05); }

.t-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  background: #f5f5f7;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #1d1d1f;
  margin-right: 1.25rem;
}

.t-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.t-title { font-weight: 700; color: #1d1d1f; margin-bottom: 0.15rem; }
.t-time { font-size: 0.8rem; color: #86868b; }
.t-amount { font-weight: 700; color: #1d1d1f; font-size: 1.1rem; }

.loading-state {
  height: 400px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #86868b;
}

.spin-icon { animation: spin 1s linear infinite; margin-bottom: 1rem; color: #007AFF; }

@keyframes spin { to { transform: rotate(360deg); } }
@keyframes slideUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }

@media (max-width: 1024px) {
  .visual-row { grid-template-columns: 1fr; }
  .stats-row { grid-template-columns: 1fr 1fr; }
}

@media (max-width: 768px) {
  .stats-row { grid-template-columns: 1fr; }
}
</style>
