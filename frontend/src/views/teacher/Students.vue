<script setup>
import { ref, onMounted, computed, nextTick } from 'vue'
import { teacherApi } from '@/api/teacher'
import { useAuthStore } from '@/stores/auth'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Info, Edit2, Trash2, User, ChevronRight, LayoutGrid, ShieldAlert } from 'lucide-vue-next'
import * as echarts from 'echarts'

const auth = useAuthStore()
const managedClasses = computed(() => auth.user?.managed_classes || [])
const selectedClassId = ref('')
const showAnomaliesOnly = ref(false)
const students = ref([])
const searchQuery = ref('')
const anomalyTab = ref('all') // 'all', 'poverty', 'abnormal'
const isLoading = ref(true)

// 详情抽屉控制
const detailVisible = ref(false)
const currentStudent = ref(null)
const studentStats = ref(null)
const chartRef = ref(null)
const submitting = ref(false)
const form = ref({
  intervention_type: '谈话资助',
  description: ''
})

// 编辑/新增弹窗控制
const editVisible = ref(false)
const isEdit = ref(false)
const studentForm = ref({
  student_id: '',
  name: '',
  class_obj: '',
  monthly_budget: 1000
})

onMounted(async () => {
  if (managedClasses.value.length > 0) {
    selectedClassId.value = managedClasses.value[0].class_id
  }
  await fetchStudents()
})

const fetchStudents = async () => {
  isLoading.value = true
  try {
    const res = await teacherApi.getStudents()
    students.value = res.data
  } catch (err) {
    ElMessage.error('获取学生列表失败')
  } finally {
    isLoading.value = false
  }
}

const filteredStudents = computed(() => {
  return students.value.filter(s => {
    // 基础搜索过滤
    const matchesSearch = s.name.includes(searchQuery.value) || s.student_id.includes(searchQuery.value)
    if (!matchesSearch) return false

    if (showAnomaliesOnly.value) {
      // 异常筛选模式：支持二级分类过滤
      let matchesType = false
      if (anomalyTab.value === 'all') {
        matchesType = ['潜在贫困', '高消费', '异常消费', '消费波动', '持续低消费', '持续高消费'].includes(s.portrait)
      } else if (anomalyTab.value === 'poverty') {
        matchesType = ['潜在贫困', '持续低消费'].includes(s.portrait)
      } else if (anomalyTab.value === 'abnormal') {
        matchesType = ['异常消费', '高消费', '消费波动', '持续高消费'].includes(s.portrait)
      }
      return matchesSearch && matchesType
    } else {
      // 班级查看模式
      return matchesSearch && s.class_obj === selectedClassId.value
    }
  })
})

const toggleAnomalyFilter = () => {
  showAnomaliesOnly.value = !showAnomaliesOnly.value
  if (showAnomaliesOnly.value) {
    selectedClassId.value = '' // 清空选中的班级，显示全局异常
  } else {
    // 恢复默认选中第一个班级
    if (managedClasses.value.length > 0) {
      selectedClassId.value = managedClasses.value[0].class_id
    }
  }
}

const initChart = (data) => {
  if (!chartRef.value || !data.length) return
  const myChart = echarts.init(chartRef.value)
  const option = {
    tooltip: { trigger: 'axis' },
    grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
    xAxis: { type: 'category', data: data.map(i => i.date) },
    yAxis: { type: 'value' },
    series: [{
      name: '每日总计',
      type: 'line',
      smooth: true,
      data: data.map(i => i.total),
      itemStyle: { color: '#007aff' },
      areaStyle: { color: 'rgba(0,122,255,0.1)' }
    }]
  }
  myChart.setOption(option)
}

const showDetails = async (student) => {
  currentStudent.value = student
  detailVisible.value = true
  studentStats.value = null // 清空旧数据
  
  try {
    const res = await teacherApi.getStudentDetails(student.student_id)
    studentStats.value = res.data
    nextTick(() => {
      if (res.data.stats) {
        initChart(res.data.stats)
      }
    })
  } catch (err) {
    ElMessage.error('获取详情失败')
  }
}

const submitIntervention = async () => {
  if (!studentStats.value?.alert_id) return
  if (!form.value.description) return ElMessage.warning('请填写干预处理说明')
  
  submitting.value = true
  try {
    await teacherApi.submitIntervention(currentStudent.value.student_id, {
      alert_id: studentStats.value.alert_id,
      ...form.value
    })
    ElMessage.success('干预记录已提交，预警已核销')
    showDetails(currentStudent.value) // 刷新详情
    fetchStudents() // 刷新列表状态
  } catch (err) {
    ElMessage.error('处理失败')
  } finally {
    submitting.value = false
  }
}

const openEdit = (student = null) => {
  if (student && student.student_id) {
    isEdit.value = true
    // 深度拷贝，防止直接修改列表数据
    studentForm.value = JSON.parse(JSON.stringify(student))
  } else {
    isEdit.value = false
    studentForm.value = {
      student_id: '',
      name: '',
      class_obj: selectedClassId.value || (managedClasses.value[0]?.class_id || ''),
      monthly_budget: 1000
    }
  }
  editVisible.value = true
}

const submitForm = async () => {
  if (!studentForm.value.name || !studentForm.value.class_obj) {
    return ElMessage.warning('请填写完整信息')
  }
  
  try {
    if (isEdit.value) {
      await teacherApi.updateStudent(studentForm.value.student_id, studentForm.value)
      ElMessage.success('学生信息已更新')
    } else {
      await teacherApi.createStudent(studentForm.value)
      ElMessage.success('新学生已成功添加')
    }
    editVisible.value = false
    fetchStudents()
  } catch (err) {
    ElMessage.error(isEdit.value ? '更新失败' : '添加失败')
  }
}

const deleteStudent = (student) => {
  ElMessageBox.confirm(`确定要删除学生 ${student.name} 吗？`, '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await teacherApi.deleteStudent(student.student_id)
      ElMessage.success('删除成功')
      fetchStudents()
    } catch (err) {
      ElMessage.error('删除失败')
    }
  })
}
</script>

<template>
  <div class="students-view animate-fade-in">
    <!-- 左侧班级导航 -->
    <aside class="class-sidebar glass">
      <div class="sidebar-header">
        <LayoutGrid :size="20" />
        <h3>我的班级</h3>
      </div>
      <div class="class-list">
        <div 
          class="class-item special"
          :class="{ active: showAnomaliesOnly }"
          @click="toggleAnomalyFilter"
        >
          <ShieldAlert :size="16" />
          <span>异常行为汇总</span>
        </div>
        <div 
          v-for="c in managedClasses" 
          :key="c.class_id"
          class="class-item"
          :class="{ active: selectedClassId === c.class_id && !showAnomaliesOnly }"
          @click="selectedClassId = c.class_id; showAnomaliesOnly = false"
        >
          <ChevronRight :size="16" v-if="selectedClassId === c.class_id && !showAnomaliesOnly" />
          <span>{{ c.class_name }}</span>
        </div>
      </div>
    </aside>

    <!-- 右侧内容区 -->
    <main class="main-content">
      <header class="content-header">
        <div class="title-group">
          <h2>{{ showAnomaliesOnly ? '全校异常行为监测' : (managedClasses.find(c => c.class_id === selectedClassId)?.class_name || '选择班级') }}</h2>
          <!-- 异常分类 Tab -->
          <div v-if="showAnomaliesOnly" class="anomaly-tabs">
            <span :class="{ active: anomalyTab === 'all' }" @click="anomalyTab = 'all'">全部异常</span>
            <span :class="{ active: anomalyTab === 'poverty' }" @click="anomalyTab = 'poverty'">潜在贫困</span>
            <span :class="{ active: anomalyTab === 'abnormal' }" @click="anomalyTab = 'abnormal'">异常消费</span>
          </div>
        </div>
        <div class="action-bar">
          <div class="search-box glass">
            <Search :size="18" />
            <input v-model="searchQuery" placeholder="搜索姓名或学号..." />
          </div>
          <el-button 
            :type="showAnomaliesOnly ? 'danger' : 'warning'" 
            plain 
            @click="toggleAnomalyFilter"
          >
            <ShieldAlert :size="18" /> {{ showAnomaliesOnly ? '返回班级列表' : '查看异常学生' }}
          </el-button>
          <el-button type="primary" @click="openEdit()">
            <Plus :size="18" /> 添加新学生
          </el-button>
        </div>
      </header>

      <div class="student-grid" v-loading="isLoading">
        <div v-for="student in filteredStudents" :key="student.student_id" class="student-card glass">
          <div class="student-main">
            <div class="avatar-box">
              <User :size="24" />
            </div>
            <div class="info">
              <div class="name-row">
                <span class="name">{{ student.name }}</span>
                <span v-if="student.portrait" class="portrait-badge" :class="{ 'danger': ['潜在贫困', '高消费', '异常消费', '消费波动', '持续低消费', '持续高消费'].includes(student.portrait) }">
                  {{ student.portrait }}
                </span>
              </div>
              <span class="sid">
                {{ showAnomaliesOnly ? student.class_name : `学号: ${student.student_id}` }}
              </span>
            </div>
          </div>
          <div class="student-stats">
            <div class="stat-item">
              <span class="label">本月预估支出</span>
              <span class="value accent">
                {{ student.predicted_expenditure ? `¥${student.predicted_expenditure.toLocaleString()}` : '暂无预测数据' }}
              </span>
            </div>
          </div>
          <div class="card-actions">
            <el-button type="primary" plain @click="showDetails(student)">
              <Info :size="14" /> 详情
            </el-button>
            <el-button type="info" plain @click="openEdit(student)">
              <Edit2 :size="14" /> 编辑
            </el-button>
            <el-button type="danger" plain @click="deleteStudent(student)">
              <Trash2 :size="14" /> 删除
            </el-button>
          </div>
        </div>
        <div v-if="!isLoading && filteredStudents.length === 0" class="empty-state">
          暂无学生数据
        </div>
      </div>
    </main>

    <!-- 右侧侧滑抽屉 (毛玻璃详情) -->
    <el-drawer
      v-model="detailVisible"
      :title="currentStudent?.name + ' 的消费分析'"
      direction="rtl"
      size="500px"
      custom-class="glass-drawer"
    >
      <div v-if="studentStats" class="drawer-content">
        <!-- 头部画像 -->
        <div class="profile-section glass">
          <div class="profile-header">
            <div class="avatar-large"><User :size="40" /></div>
            <div class="profile-text">
               <h3>{{ currentStudent.name }}</h3>
               <div class="tags">
                 <span class="id-tag"># {{ currentStudent.student_id }}</span>
                 <span class="portrait-tag" :class="{ 'danger': ['潜在贫困', '高消费', '异常消费', '消费波动', '持续低消费', '持续高消费'].includes(studentStats.portrait) }" v-if="studentStats.portrait">{{ studentStats.portrait }}</span>
                 <span class="portrait-tag empty" v-else>暂无画像数据</span>
               </div>
            </div>
          </div>
        </div>

        <!-- 关键数据 -->
        <div class="stats-boxes">
          <div class="s-box glass">
            <span class="label">近30天总消费</span>
            <span class="value">¥{{ studentStats.total_30_days.toLocaleString() }}</span>
          </div>
          <div class="s-box glass">
            <span class="label">本月预估支出</span>
            <span class="value accent">
              {{ studentStats.prediction ? `¥${studentStats.prediction.toLocaleString()}` : '--' }}
            </span>
          </div>
        </div>

        <!-- 走势图 -->
        <div class="chart-box glass">
          <h4>30天消费走势</h4>
          <div ref="chartRef" class="detail-chart"></div>
        </div>

        <!-- 智能解读 -->
        <div class="ai-box glass">
          <h4>系统智能判定</h4>
          <ul class="interpretation-list">
            <li v-for="(item, idx) in studentStats.interpretation" :key="idx">
              {{ item }}
            </li>
          </ul>
          <div v-if="studentStats.alert_id" class="handle-section">
            <el-divider content-position="left">干预处理记录</el-divider>
            <el-form label-position="top" size="small">
              <el-form-item :label="['潜在贫困', '持续低消费'].includes(studentStats.portrait) ? '资助帮扶措施' : '异常核实措施'">
                <el-select v-model="form.intervention_type" style="width: 100%">
                  <template v-if="['潜在贫困', '持续低消费'].includes(studentStats.portrait)">
                    <el-option label="谈话资助" value="谈话资助" />
                    <el-option label="生活补贴申请" value="生活补贴申请" />
                    <el-option label="勤工俭学推荐" value="勤工俭学推荐" />
                  </template>
                  <template v-else>
                    <el-option label="卡片丢失确认" value="卡片丢失确认" />
                    <el-option label="异常支出谈话" value="异常支出谈话" />
                    <el-option label="家长沟通反馈" value="家长沟通反馈" />
                  </template>
                  <el-option label="其他处理" value="其他处理" />
                </el-select>
              </el-form-item>
              <el-form-item label="详细说明">
                <el-input v-model="form.description" type="textarea" placeholder="记录本次干预的具体情况..." />
              </el-form-item>
              <div class="btn-row">
                <el-button type="primary" size="default" block @click="submitIntervention" :loading="submitting">
                  提交并核销预警
                </el-button>
              </div>
            </el-form>
          </div>
        </div>

        <!-- 帮扶历史记录 -->
        <div class="list-box glass" v-if="studentStats.interventions && studentStats.interventions.length > 0">
          <h4>历史关怀帮扶记录</h4>
          <div class="intervention-timeline">
            <div v-for="i in studentStats.interventions" :key="i.id" class="timeline-item">
              <div class="t-header">
                <div class="t-type-wrap">
                  <span class="t-type">{{ i.type }}</span>
                  <span v-if="i.alert_type" class="t-alert-type">{{ i.alert_type }}</span>
                </div>
                <span class="t-date">{{ i.date }}</span>
              </div>
              <p v-if="i.handled_summary" class="t-summary">{{ i.handled_summary }}</p>
              <p class="t-desc">{{ i.description }}</p>
              <span class="t-teacher">执行人：{{ i.teacher_name }} 老师</span>
            </div>
          </div>
        </div>

        <!-- 每日流水 -->
        <div class="list-box glass">
          <h4>每日汇总明细</h4>
          <el-table :data="studentStats.stats" stripe height="300" size="small">
            <el-table-column prop="date" label="日期" />
            <el-table-column label="当日总计">
               <template #default="scope">
                 <span class="table-amount">¥{{ scope.row.total.toFixed(2) }}</span>
               </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
      <div v-else class="drawer-loading">
         <div class="spinner"></div>
         <span>正在加载画像数据...</span>
      </div>
    </el-drawer>

    <!-- 编辑/新增弹窗 -->
    <el-dialog v-model="editVisible" :title="isEdit ? '编辑学生信息' : '添加学生'" width="450px" align-center>
      <el-form :model="studentForm" label-position="top">
        <el-form-item label="学生姓名">
          <el-input v-model="studentForm.name" placeholder="输入姓名"></el-input>
        </el-form-item>
        <el-form-item label="所属班级">
          <el-select v-model="studentForm.class_obj" placeholder="选择班级" style="width: 100%">
            <el-option v-for="c in managedClasses" :key="c.class_id" :label="c.class_name" :value="c.class_id"></el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="每月生活费预估 (元)">
          <el-input-number v-model="studentForm.monthly_budget" :min="0" style="width: 100%"></el-input-number>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm">确定保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.students-view {
  display: flex;
  height: calc(100vh - 64px);
  background: #fbfbfd;
}

/* 侧边栏 */
.class-sidebar {
  width: 280px;
  padding: 1.5rem;
  margin: 1.5rem;
  border-radius: 24px;
}

.sidebar-header {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  margin-bottom: 2rem;
  color: #1d1d1f;
}

.sidebar-header h3 { font-weight: 700; font-size: 1.2rem; }

.class-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.class-item {
  padding: 1rem 1.2rem;
  border-radius: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 0.8rem;
  transition: all 0.2s ease;
  color: #86868b;
  font-weight: 500;
}

.class-item:hover { background: rgba(0,0,0,0.03); color: #1d1d1f; }
.class-item.active { background: #007aff; color: white; box-shadow: 0 4px 12px rgba(0,122,255,0.3); }

/* 主内容区 */
.main-content {
  flex: 1;
  padding: 2rem;
  overflow-y: auto;
}

.content-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
  gap: 2rem;
}

.anomaly-tabs {
  display: flex;
  gap: 1rem;
  background: rgba(0,0,0,0.03);
  padding: 4px;
  border-radius: 12px;
}

.anomaly-tabs span {
  padding: 6px 16px;
  border-radius: 8px;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.2s;
  color: #86868b;
}

.anomaly-tabs span.active {
  background: white;
  color: #007aff;
  box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}

.content-header h2 { font-size: 1.8rem; font-weight: 700; color: #1d1d1f; }

.action-bar {
  display: flex;
  gap: 1.5rem;
}

.search-box {
  display: flex;
  align-items: center;
  padding: 0 1rem;
  border-radius: 12px;
  width: 280px;
}

.search-box input {
  border: none;
  background: transparent;
  padding: 0.8rem;
  outline: none;
  flex: 1;
}

/* 学生卡片 */
.student-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 1.5rem;
}

.student-card {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
}

.student-main {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.avatar-box {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background: #f2f2f7;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #007aff;
}

.info { display: flex; flex-direction: column; flex: 1; }
.name-row { display: flex; align-items: center; gap: 0.8rem; }
.name { font-size: 1.15rem; font-weight: 700; color: #1d1d1f; }
.portrait-badge {
  background: #34c759;
  color: white;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 0.75rem;
}
.portrait-badge.danger {
  background: #ff4d4f;
}
.sid { font-size: 0.85rem; color: #86868b; margin-top: 2px; }

.student-stats {
  background: rgba(0,0,0,0.02);
  padding: 1rem;
  border-radius: 12px;
}

.stat-item { display: flex; justify-content: space-between; align-items: center; }
.stat-item .label { font-size: 0.9rem; color: #86868b; }
.stat-item .value { font-size: 1.1rem; font-weight: 700; color: #34c759; }
.stat-item .value.accent { color: #007aff; }

.card-actions {
  display: flex;
  gap: 0.5rem;
}
.card-actions .el-button { flex: 1; }

/* 抽屉样式 */
:deep(.glass-drawer) {
  background: rgba(255, 255, 255, 0.7) !important;
  backdrop-filter: blur(20px) !important;
  border-left: 1px solid rgba(255, 255, 255, 0.3) !important;
}

.drawer-content {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.profile-section { padding: 1.5rem; }
.profile-header { display: flex; align-items: center; gap: 1.2rem; }
.avatar-large {
  width: 70px;
  height: 70px;
  border-radius: 20px;
  background: white;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #007aff;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.profile-text h3 { font-size: 1.5rem; font-weight: 700; margin-bottom: 0.5rem; }
.tags { display: flex; gap: 0.6rem; }
.id-tag { color: #86868b; font-size: 0.9rem; }
.portrait-tag {
  background: #007aff;
  color: white;
  padding: 2px 10px;
  border-radius: 6px;
  font-size: 0.8rem;
}
.portrait-tag.danger {
  background: #ff4d4f;
}
.portrait-tag.empty { background: #e5e5e7; color: #86868b; }

.stats-boxes { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.s-box { padding: 1.2rem; display: flex; flex-direction: column; gap: 0.4rem; }
.s-box .label { font-size: 0.8rem; color: #86868b; }
.s-box .value { font-size: 1.3rem; font-weight: 700; color: #1d1d1f; }
.s-box .value.accent { color: #007aff; }

.chart-box, .ai-box, .list-box { padding: 1.5rem; }
h4 { font-size: 1rem; font-weight: 700; margin-bottom: 1rem; color: #1d1d1f; }

.detail-chart { height: 250px; }

.interpretation-list {
  padding-left: 1.2rem;
  color: #424245;
  font-size: 0.9rem;
  line-height: 1.6;
}

.handle-section { margin-top: 2rem; }
.btn-row { margin-top: 1.5rem; }

.table-amount { font-weight: 600; color: #1d1d1f; }

.drawer-loading {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: #86868b;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #e5e5e7;
  border-top-color: #007aff;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin { to { transform: rotate(360deg); } }

.class-item.special.active { background: #ff4d4f; color: white; box-shadow: 0 4px 12px rgba(255,77,79,0.3); }
.class-item.special { margin-bottom: 0.5rem; border-bottom: 1px solid rgba(0,0,0,0.05); padding-bottom: 1rem; }

.intervention-timeline {
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
}

.timeline-item {
  padding-left: 1rem;
  border-left: 2px solid #ff4d4f;
  position: relative;
}

.timeline-item::before {
  content: '';
  position: absolute;
  left: -7px;
  top: 0;
  width: 12px;
  height: 12px;
  background: white;
  border: 2px solid #ff4d4f;
  border-radius: 50%;
}

.t-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.t-type-wrap {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.t-type {
  font-weight: 700;
  font-size: 0.95rem;
  padding: 2px 10px;
  border-radius: 999px;
  background: rgba(255,77,79,0.10);
  color: #ff4d4f;
}

.t-alert-type {
  font-size: 0.78rem;
  color: #6b7280;
  background: rgba(107,114,128,0.12);
  padding: 2px 8px;
  border-radius: 999px;
}

.t-date {
  font-size: 0.8rem;
  color: #86868b;
}

.t-desc {
  font-size: 0.9rem;
  color: #424245;
  line-height: 1.5;
  margin-bottom: 0.4rem;
  background: rgba(0,0,0,0.02);
  padding: 8px;
  border-radius: 8px;
}

.t-summary {
  margin: 0 0 0.5rem;
  font-size: 0.88rem;
  color: #111827;
  font-weight: 600;
}

.t-teacher {
  font-size: 0.8rem;
  color: #007aff;
  font-weight: 500;
}

.empty-state {
  grid-column: 1 / -1;
  padding: 4rem;
  text-align: center;
  color: #86868b;
}
</style>
