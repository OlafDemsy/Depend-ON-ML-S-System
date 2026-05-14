<template>
  <div class="billing-page animate-fade-in">
    <div class="glass flex-container">
      <header class="card-header border-bottom">
        <h3>消费账单明细</h3>
        <div class="header-actions">
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="-"
            start-placeholder="开始"
            end-placeholder="结束"
            value-format="YYYY-MM-DD"
            @change="fetchData"
            class="glass-picker"
          />
          <el-select 
            v-model="filterType" 
            placeholder="消费类别" 
            clearable 
            @change="fetchData"
            class="glass-select"
            style="width: 140px"
          >
            <el-option label="餐饮" value="餐饮" />
            <el-option label="购物" value="购物" />
            <el-option label="充值" value="充值" />
            <el-option label="其他" value="其他" />
          </el-select>
        </div>
      </header>

      <!-- 流水核心区 -->
      <div class="table-wrapper" v-loading="loading">
        <el-table 
          :data="transactions" 
          style="width: 100%"
          class="fluid-table"
          height="100%"
          :row-class-name="'glass-row'"
        >
          <el-table-column prop="time" label="交易时间" min-width="180">
            <template #default="scope">
              <span class="mono-time">{{ formatTime(scope.row.time) }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="consume_type" label="交易类别" width="140">
            <template #default="scope">
              <span class="tag" :class="getTypeClass(scope.row.consume_type)">
                <span class="dot"></span>
                {{ scope.row.consume_type }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="location" label="消费地点" min-width="200" />
          <el-table-column prop="amount" label="变动金额" width="180" align="right">
            <template #default="scope">
              <span class="amount-val" :class="scope.row.consume_type === '充值' ? 'positive' : 'negative'">
                {{ scope.row.consume_type === '充值' ? '+' : '-' }}{{ parseFloat(scope.row.amount).toFixed(2) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { studentApi } from '@/api/student'
import { ElMessage } from 'element-plus'

const transactions = ref([])
const loading = ref(false)
const dateRange = ref([])
const filterType = ref('')

const fetchData = async () => {
  loading.value = true
  try {
    const params = {}
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    if (filterType.value) {
      params.type = filterType.value
    }
    
    const res = await studentApi.getTransactions(params)
    transactions.value = res.data
  } catch (err) {
    ElMessage.error('无法获取账单数据，请稍后重试')
  } finally {
    loading.value = false
  }
}

const formatTime = (timeStr) => {
  if (!timeStr) return ''
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN', { 
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit'
  })
}

const getTypeClass = (type) => {
  const map = { '餐饮': 'blue', '购物': 'orange', '充值': 'green', '其他': 'gray' }
  return map[type] || 'gray'
}

onMounted(() => {
  fetchData()
})
</script>

<style scoped>
.billing-page {
  height: calc(100vh - 120px);
}

.flex-container {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.card-header.border-bottom {
  padding: 24px 32px;
  margin-bottom: 0;
  border-bottom: 1px solid rgba(0,0,0,0.04);
}

.header-actions {
  display: flex;
  gap: 16px;
}

.table-wrapper {
  flex: 1;
  padding: 8px 32px 32px 32px;
  overflow: hidden;
}

/* 标签系统 */
.tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 20px;
  font-size: 0.85rem;
  font-weight: 600;
}
.dot { width: 6px; height: 6px; border-radius: 50%; }

.tag.blue { background: rgba(0, 122, 255, 0.1); color: #007aff; }
.tag.blue .dot { background: #007aff; }

.tag.orange { background: rgba(255, 149, 0, 0.1); color: #ff9500; }
.tag.orange .dot { background: #ff9500; }

.tag.green { background: rgba(52, 199, 89, 0.1); color: #34c759; }
.tag.green .dot { background: #34c759; }

.tag.gray { background: rgba(142, 142, 147, 0.1); color: #8e8e93; }
.tag.gray .dot { background: #8e8e93; }

/* 文本与格式 */
.mono-time {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.9rem;
  color: #86868b;
}

.amount-val {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 1.15rem;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.amount-val.positive { color: #34c759; }
.amount-val.negative { color: #1d1d1f; }

/* 覆盖 Element UI 表格的刚硬样式 */
:deep(.fluid-table) {
  --el-table-border-color: transparent;
  --el-table-header-bg-color: transparent;
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  background-color: transparent !important;
}

:deep(.fluid-table th.el-table__cell) {
  font-weight: 600;
  color: var(--text-secondary);
  border-bottom: 1px solid rgba(0,0,0,0.04);
  padding: 16px 0;
}

:deep(.fluid-table td.el-table__cell) {
  border-bottom: 1px solid rgba(0,0,0,0.02);
  padding: 20px 0;
  color: var(--text-primary);
}

:deep(.el-table__inner-wrapper::before) {
  display: none;
}

:deep(.glass-row:hover > td.el-table__cell) {
  background-color: rgba(0, 0, 0, 0.015) !important;
}

/* 覆盖选择器与日期选择器样式以匹配 Glass 背景 */
:deep(.el-input__wrapper) {
  box-shadow: 0 0 0 1px rgba(0,0,0,0.05) inset;
  background-color: rgba(255,255,255,0.5);
  border-radius: 12px;
}
:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px rgba(0,0,0,0.1) inset;
}
:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px var(--primary-neon) inset;
}
</style>
