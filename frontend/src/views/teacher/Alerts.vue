<script setup>
import { ref, onMounted } from 'vue'
import { teacherApi } from '@/api/teacher'
import { ElMessage } from 'element-plus'
import { ShieldAlert, ExternalLink, Heart } from 'lucide-vue-next'

const alerts = ref([])
const isLoading = ref(true)

// 帮扶处理相关
const dialogVisible = ref(false)
const submittings = ref(false)
const currentAlert = ref(null)
const form = ref({
  intervention_type: '谈话资助',
  description: ''
})

const fetchAlerts = async () => {
  isLoading.value = true
  try {
    const res = await teacherApi.getAlerts()
    alerts.value = res.data
  } catch (err) {
    ElMessage.error('获取资助名单失败')
  } finally {
    isLoading.value = false
  }
}

const openIntervention = (item) => {
  currentAlert.value = item
  form.value = {
    intervention_type: '谈话资助',
    description: ''
  }
  dialogVisible.value = true
}

const submitForm = async () => {
  if (!form.value.description) {
    return ElMessage.warning('请填写帮扶情况说明')
  }
  
  submittings.value = true
  try {
    await teacherApi.submitIntervention(currentAlert.value.student_id, {
      alert_id: currentAlert.value.alert_id,
      ...form.value
    })
    ElMessage.success('帮扶记录已提交，预警已核销')
    dialogVisible.value = false
    fetchAlerts()
  } catch (err) {
    ElMessage.error('提交失败，请重试')
  } finally {
    submittings.value = false
  }
}

onMounted(fetchAlerts)
</script>

<template>
  <div class="alerts-view animate-fade-in">
    <header class="page-header">
      <div class="header-content">
        <h1>精准资助关怀名单</h1>
        <p>系统为您汇总了所在班级中消费水平显著低于平均值的学生，建议重点关注。</p>
      </div>
    </header>

    <div v-loading="isLoading" class="alert-list">
      <div v-for="item in alerts" :key="item.student_id" class="alert-item glass">
        <div class="alert-main">
          <div class="alert-icon">
            <Heart :size="24" />
          </div>
          <div class="student-info">
            <div class="name-row">
              <h3>{{ item.name }}</h3>
              <span class="class-tag">{{ item.class_name }}</span>
            </div>
            <p class="id">学号: {{ item.student_id }}</p>
          </div>
        </div>

        <div class="comparison-stats">
          <div class="comp-box">
            <span class="label">该生消费水平</span>
            <span class="value low">¥{{ item.avg_spending }} / 天</span>
          </div>
          <div class="comp-box divider"></div>
          <div class="comp-box">
            <span class="label">班级平均水平</span>
            <span class="value">¥{{ item.class_avg }} / 天</span>
          </div>
        </div>

        <div class="alert-actions">
          <p class="tip">消费仅为班级的 {{ Math.round((item.avg_spending / item.class_avg) * 100) }}%</p>
          <div class="btn-group">
            <el-button type="danger" @click="openIntervention(item)">
              <Heart :size="16" /> 帮扶记录
            </el-button>
            <router-link :to="{ path: '/teacher/students', query: { search: item.name } }">
              <el-button type="primary" plain>
                详情 <ExternalLink :size="16" />
              </el-button>
            </router-link>
          </div>
        </div>
      </div>

      <div v-if="!isLoading && alerts.length === 0" class="empty-state glass">
        <ShieldAlert :size="48" />
        <h3>目前没有新增的贫困预警学生</h3>
        <p>所有管理班级的学生消费水均在正常范围内。</p>
      </div>
    </div>

    <!-- 帮扶记录弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="'关怀帮扶记录 - ' + currentAlert?.name"
      width="450px"
      append-to-body
      class="intervention-dialog"
    >
      <el-form label-position="top">
        <el-form-item label="关怀措施">
          <el-select v-model="form.intervention_type" placeholder="选择关怀类型" style="width: 100%">
            <el-option label="谈话资助" value="谈话资助" />
            <el-option label="心理疏导" value="心理疏导" />
            <el-option label="生活补贴申请" value="生活补贴申请" />
            <el-option label="勤工俭学推荐" value="勤工俭学推荐" />
            <el-option label="其他关怀" value="其他关怀" />
          </el-select>
        </el-form-item>
        <el-form-item label="情况描述与记录">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="4"
            placeholder="请详细描述本次谈话情况或采取的措施..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="danger" @click="submitForm" :loading="submittings">
            确认并核销预警
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.alerts-view {
  padding: 2rem;
  max-width: 1000px;
  margin: 0 auto;
}

.page-header {
  margin-bottom: 3rem;
  text-align: center;
}

.page-header h1 {
  font-size: 2rem;
  font-weight: 700;
  margin-bottom: 0.8rem;
}

.page-header p {
  color: #86868b;
  max-width: 600px;
  margin: 0 auto;
}

.alert-list {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.alert-item {
  display: grid;
  grid-template-columns: 1fr 1.5fr 1fr;
  align-items: center;
  padding: 2rem;
  gap: 2rem;
}

.alert-main {
  display: flex;
  align-items: center;
  gap: 1.2rem;
}

.alert-icon {
  width: 56px;
  height: 56px;
  background: #ffebeb;
  color: #ff3b30;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.student-info h3 {
  font-size: 1.2rem;
  font-weight: 600;
}

.name-row {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  margin-bottom: 4px;
}

.class-tag {
  font-size: 0.75rem;
  background: #f2f2f7;
  padding: 2px 8px;
  border-radius: 4px;
  color: #86868b;
}

.student-info .id {
  font-size: 0.85rem;
  color: #86868b;
}

.comparison-stats {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 2rem;
}

.comp-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.comp-box .label {
  font-size: 0.8rem;
  color: #86868b;
}

.comp-box .value {
  font-size: 1.1rem;
  font-weight: 700;
}

.comp-box .value.low {
  color: #ff3b30;
}

.divider {
  width: 1px;
  height: 30px;
  background: #e5e5e7;
}

.alert-actions {
  text-align: right;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.8rem;
}

.alert-actions .tip {
  font-size: 0.8rem;
  color: #ff3b30;
  font-weight: 600;
  background: #ffebeb;
  padding: 4px 10px;
  border-radius: 12px;
}

.empty-state {
  padding: 5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1.2rem;
  color: #86868b;
  text-align: center;
}

.empty-state h3 {
  color: #1d1d1f;
  margin-top: 1rem;
}
</style>
