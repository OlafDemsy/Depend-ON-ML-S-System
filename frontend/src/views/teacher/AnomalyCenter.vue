<script setup>
import { ref, computed, onMounted } from 'vue'
import { teacherApi } from '@/api/teacher'
import { ElMessage } from 'element-plus'
import { ShieldAlert, User, Search, MessageSquare, Heart, CheckCircle, Clock, Eye, FileText } from 'lucide-vue-next'

const alerts = ref([])
const isLoading = ref(true)
const activeTab = ref('pending')
const filterType = ref('all')
const searchQuery = ref('')

const dialogVisible = ref(false)
const currentAlert = ref(null)
const submitting = ref(false)
const form = ref({
  intervention_type: '',
  description: ''
})

const recordDetailVisible = ref(false)
const recordDetailLoading = ref(false)
const recordDetail = ref(null)

const fetchAlerts = async () => {
  isLoading.value = true
  try {
    const res = await teacherApi.getAlerts()
    alerts.value = res.data
  } catch (err) {
    ElMessage.error('获取预警列表失败')
  } finally {
    isLoading.value = false
  }
}

const filteredAlerts = computed(() => {
  return alerts.value.filter((item) => {
    const matchesStatus = activeTab.value === 'pending' ? item.is_processed === 0 : item.is_processed === 1
    if (!matchesStatus) return false

    const matchesType =
      filterType.value === 'all' ||
      (filterType.value === 'poverty' && ['潜在贫困', '持续低消费'].includes(item.alert_type)) ||
      (filterType.value === 'abnormal' && ['异常消费', '高消费', '消费波动', '持续高消费'].includes(item.alert_type))

    if (!matchesType) return false

    const keyword = searchQuery.value.trim()
    if (!keyword) return true

    return [item.student_name, item.student_id, item.class_name].some((field) =>
      String(field || '').includes(keyword)
    )
  })
})

const stats = computed(() => {
  const total = alerts.value.length
  const processed = alerts.value.filter((item) => item.is_processed === 1).length
  return {
    total,
    processed,
    pending: total - processed
  }
})

const openIntervention = (item) => {
  currentAlert.value = item
  form.value = {
    intervention_type: ['潜在贫困', '持续低消费'].includes(item.alert_type) ? '谈话资助' : '卡片丢失确认',
    description: ''
  }
  dialogVisible.value = true
}

const submitIntervention = async () => {
  if (!form.value.description) {
    ElMessage.warning('请填写处理说明')
    return
  }

  submitting.value = true
  try {
    await teacherApi.submitIntervention(currentAlert.value.student_id, {
      alert_id: currentAlert.value.alert_id,
      ...form.value
    })
    ElMessage.success('处理成功，已生成帮扶记录')
    dialogVisible.value = false
    await fetchAlerts()
  } catch (err) {
    ElMessage.error('提交失败，请重试')
  } finally {
    submitting.value = false
  }
}

const openRecordDetail = async (item) => {
  recordDetailVisible.value = true
  recordDetailLoading.value = true
  recordDetail.value = {
    currentAlert: item,
    record: null,
    interventions: []
  }

  try {
    const res = await teacherApi.getStudentDetails(item.student_id)
    const interventions = Array.isArray(res.data.interventions) ? res.data.interventions : []
    const matchedRecord = interventions.find((record) => record.alert_id === item.alert_id) || null

    recordDetail.value = {
      ...res.data,
      currentAlert: item,
      interventions,
      record: matchedRecord
    }
  } catch (error) {
    ElMessage.error('获取详情失败')
    recordDetailVisible.value = false
  } finally {
    recordDetailLoading.value = false
  }
}

onMounted(fetchAlerts)
</script>

<template>
  <div class="anomaly-center animate-fade-in">
    <header class="page-header glass">
      <div class="title-section">
        <p class="eyebrow">异常行为干预</p>
        <h1>异常处理中心</h1>
        <p>集中查看系统识别出的异常预警，并快速处理或回看历史干预详情。</p>
      </div>
      <div class="stats-overview">
        <div class="stat-card">
          <span class="label">累计发现</span>
          <span class="value">{{ stats.total }}</span>
        </div>
        <div class="stat-card danger">
          <span class="label">待处理</span>
          <span class="value">{{ stats.pending }}</span>
        </div>
        <div class="stat-card success">
          <span class="label">已归档</span>
          <span class="value">{{ stats.processed }}</span>
        </div>
      </div>
    </header>

    <main class="content-body glass">
      <div class="toolbar">
        <div class="tabs">
          <button :class="{ active: activeTab === 'pending' }" @click="activeTab = 'pending'">
            <Clock :size="18" /> 待核实处理
          </button>
          <button :class="{ active: activeTab === 'processed' }" @click="activeTab = 'processed'">
            <CheckCircle :size="18" /> 历史处理记录
          </button>
        </div>

        <div class="filters">
          <el-select v-model="filterType" size="default" style="width: 150px">
            <el-option label="全部类型" value="all" />
            <el-option label="潜在贫困" value="poverty" />
            <el-option label="异常消费" value="abnormal" />
          </el-select>
          <div class="search-box">
            <Search :size="16" />
            <input v-model="searchQuery" placeholder="搜索姓名、学号或班级..." />
          </div>
        </div>
      </div>

      <div class="alert-list" v-loading="isLoading">
        <div v-for="item in filteredAlerts" :key="item.alert_id" class="alert-card glass">
          <div class="card-top">
            <div class="student-info">
              <div class="avatar"><User :size="20" /></div>
              <div>
                <h4>{{ item.student_name }}</h4>
                <span class="sid">{{ item.student_id }} | {{ item.class_name }}</span>
              </div>
            </div>
            <span class="type-badge" :class="['潜在贫困', '持续低消费'].includes(item.alert_type) ? 'poverty' : 'abnormal'">
              {{ item.alert_type }}
            </span>
          </div>

          <div class="alert-details">
            <p v-if="item.alert_type === '潜在贫困'">系统识别到近期消费偏低，建议进一步核实家庭和生活情况。</p>
            <p v-else-if="item.alert_type === '持续低消费'">横向对比发现该生长期日均消费显著低于全校平均水平，建议核实是否存在经济困难。</p>
            <p v-else-if="item.alert_type === '持续高消费'">横向对比发现该生长期日均消费显著高于全校平均水平，建议了解消费情况。</p>
            <p v-else>系统识别到异常支出波动，建议核实是否存在卡片丢失、误刷或临时大额消费。</p>
          </div>

          <div class="card-footer">
            <span class="date">
              <template v-if="item.is_processed === 1 && item.processed_at">
                已归档于 {{ item.processed_at }}
              </template>
              <template v-else>
                AI 实时预警识别
              </template>
            </span>

            <div class="action-group">
              <el-button
                v-if="item.is_processed === 0"
                type="primary"
                size="small"
                @click="openIntervention(item)"
              >
                <MessageSquare :size="14" /> 立即处理
              </el-button>
              <template v-else>
                <el-button size="small" plain @click="openRecordDetail(item)">
                  <Eye :size="14" /> 查看详情
                </el-button>
                <span class="processed-tag">已完成归档</span>
              </template>
            </div>
          </div>
        </div>

        <div v-if="!isLoading && filteredAlerts.length === 0" class="empty-state">
          <ShieldAlert :size="48" />
          <p>暂无符合条件的预警记录</p>
        </div>
      </div>
    </main>

    <el-dialog
      v-model="dialogVisible"
      :title="'异常处理 - ' + currentAlert?.student_name"
      width="460px"
      append-to-body
    >
      <el-form label-position="top">
        <el-form-item label="处理类型">
          <el-select v-model="form.intervention_type" style="width: 100%">
            <template v-if="['潜在贫困', '持续低消费'].includes(currentAlert?.alert_type)">
              <el-option label="谈话资助" value="谈话资助" />
              <el-option label="生活补助申请" value="生活补助申请" />
              <el-option label="勤工助学推荐" value="勤工助学推荐" />
            </template>
            <template v-else>
              <el-option label="卡片丢失确认" value="卡片丢失确认" />
              <el-option label="异常支出谈话" value="异常支出谈话" />
              <el-option label="家长沟通反馈" value="家长沟通反馈" />
            </template>
            <el-option label="其他处理" value="其他处理" />
          </el-select>
        </el-form-item>
        <el-form-item label="处理说明">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="请记录本次核实处理的具体过程..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitIntervention">确认提交</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="recordDetailVisible"
      title="处理详情"
      width="560px"
      append-to-body
    >
      <div v-loading="recordDetailLoading" class="record-detail">
        <template v-if="recordDetail">
          <section class="detail-hero glass">
            <div class="detail-head">
              <div>
                <p class="eyebrow">历史处理</p>
                <h3>{{ recordDetail.currentAlert?.student_name }}</h3>
                <p class="sid">{{ recordDetail.currentAlert?.student_id }} | {{ recordDetail.currentAlert?.class_name }}</p>
              </div>
              <span class="type-badge" :class="['潜在贫困', '持续低消费'].includes(recordDetail.currentAlert?.alert_type) ? 'poverty' : 'abnormal'">
                {{ recordDetail.currentAlert?.alert_type }}
              </span>
            </div>

            <div class="detail-grid">
              <div class="detail-box">
                <span class="label">状态</span>
                <strong>{{ recordDetail.currentAlert?.is_processed === 1 ? '已处理' : '待处理' }}</strong>
              </div>
              <div class="detail-box">
                <span class="label">时间</span>
                <strong>{{ recordDetail.currentAlert?.processed_at || 'AI 识别中' }}</strong>
              </div>
            </div>
          </section>

          <section class="detail-section glass">
            <div class="section-title">
              <FileText :size="16" />
              <h4>当时是怎么处理的</h4>
            </div>

            <div v-if="recordDetail.record" class="handling-card">
              <div class="handling-top">
                <span class="handling-type">{{ recordDetail.record.type }}</span>
                <span class="handling-date">{{ recordDetail.record.date }}</span>
              </div>
              <p class="handling-summary">{{ recordDetail.record.description }}</p>
              <div class="handling-meta">
                <span>执行教师：{{ recordDetail.record.teacher_name }}</span>
                <span v-if="recordDetail.record.alert_type">关联预警：{{ recordDetail.record.alert_type }}</span>
              </div>
            </div>

            <div v-else class="empty-mini">当前这条预警暂无已归档处理记录。</div>
          </section>

          <section class="detail-section glass">
            <div class="section-title">
              <Clock :size="16" />
              <h4>历史处理记录</h4>
            </div>

            <div v-if="recordDetail.interventions.length > 0" class="timeline">
              <div v-for="record in recordDetail.interventions" :key="record.id" class="timeline-item">
                <div class="timeline-top">
                  <div class="timeline-type-wrap">
                    <span class="timeline-type">{{ record.type }}</span>
                    <span v-if="record.alert_type" class="timeline-tag">{{ record.alert_type }}</span>
                  </div>
                  <span class="timeline-date">{{ record.date }}</span>
                </div>
                <p class="timeline-summary">{{ record.description }}</p>
              </div>
            </div>

            <div v-else class="empty-mini">暂无历史处理记录。</div>
          </section>
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.anomaly-center {
  max-width: 1380px;
  margin: 0 auto;
  padding: 20px 24px 28px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 20px;
  padding: 24px 28px;
  margin-bottom: 18px;
}

.eyebrow {
  margin: 0 0 8px;
  color: #6b7280;
  font-size: 0.82rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.title-section h1 {
  margin: 0 0 8px;
  font-size: 1.9rem;
  line-height: 1.15;
  color: var(--text-primary);
}

.title-section p {
  margin: 0;
  color: var(--text-secondary);
}

.stats-overview {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
  min-width: 420px;
}

.stat-card {
  padding: 16px 18px;
  border-radius: 20px;
  background: rgba(255,255,255,0.76);
  border: 1px solid rgba(0,0,0,0.04);
}

.stat-card .label {
  display: block;
  font-size: 0.84rem;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.stat-card .value {
  font-size: 1.8rem;
  font-weight: 800;
  color: var(--text-primary);
}

.stat-card.danger .value { color: #ff3b30; }
.stat-card.success .value { color: #34c759; }

.content-body {
  border-radius: 28px;
  padding: 22px 24px 26px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 22px;
}

.tabs {
  display: flex;
  gap: 8px;
  padding: 4px;
  background: rgba(0,0,0,0.03);
  border-radius: 14px;
}

.tabs button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-weight: 600;
  padding: 10px 18px;
  border-radius: 10px;
  cursor: pointer;
}

.tabs button.active {
  background: white;
  color: var(--primary-neon);
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.filters {
  display: flex;
  align-items: center;
  gap: 14px;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 300px;
  padding: 0 14px;
  border-radius: 14px;
  background: white;
  border: 1px solid rgba(0,0,0,0.05);
}

.search-box input {
  width: 100%;
  border: none;
  outline: none;
  background: transparent;
  padding: 12px 0;
  color: var(--text-primary);
}

.alert-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(380px, 1fr));
  gap: 16px;
}

.alert-card {
  padding: 20px 22px;
  border-radius: 24px;
  border: 1px solid rgba(0,0,0,0.04);
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.alert-card:hover {
  transform: translateY(-2px);
}

.card-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.student-info {
  display: flex;
  align-items: center;
  gap: 14px;
}

.avatar {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0,122,255,0.08);
  color: var(--primary-neon);
  flex-shrink: 0;
}

.student-info h4 {
  margin: 0 0 4px;
  font-size: 1.08rem;
  color: var(--text-primary);
}

.sid {
  font-size: 0.84rem;
  color: var(--text-secondary);
}

.type-badge {
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 700;
}

.type-badge.poverty {
  background: rgba(255, 59, 48, 0.1);
  color: #ff3b30;
}

.type-badge.abnormal {
  background: rgba(0, 122, 255, 0.1);
  color: #007aff;
}

.alert-details {
  color: #45454a;
  line-height: 1.6;
  font-size: 0.94rem;
  min-height: 52px;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  border-top: 1px solid rgba(0,0,0,0.05);
  padding-top: 14px;
}

.date {
  font-size: 0.84rem;
  color: var(--text-tertiary);
}

.action-group {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.processed-tag {
  color: #34c759;
  font-size: 0.88rem;
  font-weight: 700;
}

.empty-state {
  grid-column: 1 / -1;
  min-height: 320px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 14px;
  color: var(--text-tertiary);
}

.detail-drawer {
  padding: 6px 0 10px;
}

.detail-hero,
.detail-section {
  padding: 18px 18px;
  border-radius: 22px;
  margin-bottom: 14px;
}

.detail-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.detail-head h3 {
  margin: 0 0 6px;
  font-size: 1.1rem;
  color: var(--text-primary);
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  margin-top: 14px;
}

.detail-box {
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(255,255,255,0.72);
}

.detail-box .label {
  display: block;
  font-size: 0.8rem;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.detail-box strong {
  font-size: 0.95rem;
  color: var(--text-primary);
}

.detail-note {
  margin: 14px 0 0;
  color: #4b5563;
  line-height: 1.6;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.section-title h4 {
  margin: 0;
  font-size: 1rem;
  color: var(--text-primary);
}

.handling-card {
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(0, 122, 255, 0.04);
  border: 1px solid rgba(0, 122, 255, 0.1);
}

.handling-top,
.timeline-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}

.handling-type,
.timeline-type {
  display: inline-flex;
  align-items: center;
  padding: 3px 10px;
  border-radius: 999px;
  background: rgba(0,122,255,0.1);
  color: #007aff;
  font-size: 0.78rem;
  font-weight: 700;
}

.handling-date,
.timeline-date {
  font-size: 0.8rem;
  color: var(--text-tertiary);
}

.handling-summary,
.timeline-summary {
  margin: 10px 0 8px;
  font-weight: 700;
  color: var(--text-primary);
}

.handling-desc,
.timeline-desc {
  margin: 0;
  color: #4b5563;
  line-height: 1.6;
}

.handling-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 12px;
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.empty-mini {
  color: var(--text-secondary);
  padding: 10px 0 4px;
}

.timeline {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.timeline-item {
  padding: 14px 16px;
  border-radius: 18px;
  background: rgba(255,255,255,0.7);
  border: 1px solid rgba(0,0,0,0.04);
}

.timeline-type-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.timeline-tag {
  font-size: 0.75rem;
  color: #6b7280;
  background: rgba(107,114,128,0.12);
  padding: 3px 8px;
  border-radius: 999px;
}

.timeline-summary {
  font-size: 0.9rem;
}

.timeline-desc {
  font-size: 0.88rem;
}

@media (max-width: 1200px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }

  .stats-overview {
    min-width: 0;
  }

  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }

  .filters {
    justify-content: space-between;
  }
}

@media (max-width: 768px) {
  .anomaly-center {
    padding: 16px;
  }

  .page-header,
  .content-body {
    padding: 18px;
  }

  .stats-overview,
  .alert-list,
  .detail-grid {
    grid-template-columns: 1fr;
  }

  .filters {
    flex-direction: column;
    align-items: stretch;
  }

  .search-box {
    width: 100%;
  }

  .card-footer,
  .handling-top,
  .timeline-top,
  .detail-head {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
