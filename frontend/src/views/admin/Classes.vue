<template>
  <div class="admin-classes animate-fade-in">
    <div class="glass flex-container">
      <header class="card-header border-bottom">
        <h3>全校班级管理</h3>
        <el-button type="primary" class="add-btn" @click="showAddDialog = true" round>
          添加新班级
        </el-button>
      </header>

      <div class="table-wrapper" v-loading="loading">
        <el-table 
          :data="classesData" 
          style="width: 100%" 
          class="fluid-table"
          height="100%"
          :row-class-name="'glass-row'"
        >
          <el-table-column prop="class_id" label="班级代码 (ID)" width="160">
            <template #default="scope">
              <span class="mono-time">{{ scope.row.class_id }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="class_name" label="班级名称">
            <template #default="scope">
              <span class="user-name">{{ scope.row.class_name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="department" label="所属院系" min-width="150" />
          <el-table-column prop="grade" label="年级/届" width="120" />
          <el-table-column label="操作" width="220" align="right">
            <template #default="scope">
              <el-button size="small" type="primary" plain round @click="viewClassStats(scope.row.class_id)">查看统计</el-button>
              <el-popconfirm title="确定要删除此班级吗？相关联的学生和数据可能也会受到影响。" @confirm="handleDelete(scope.row.class_id)">
                <template #reference>
                  <el-button size="small" type="danger" round>删除班级</el-button>
                </template>
              </el-popconfirm>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 创建班级模态框 -->
    <el-dialog v-model="showAddDialog" title="创建新班级" width="400px" custom-class="glass">
      <el-form label-position="top">
        <el-form-item label="班级代码 (ID)">
          <el-input v-model="newClass.class_id" placeholder="例如: 202401" />
        </el-form-item>
        <el-form-item label="班级名称">
          <el-input v-model="newClass.class_name" placeholder="例如: 2024级计科01班" />
        </el-form-item>
        <el-form-item label="所属院系">
          <el-input v-model="newClass.department" placeholder="例如: 计算机学院" />
        </el-form-item>
        <el-form-item label="入学年份">
          <el-input v-model="newClass.grade" placeholder="例如: 2024" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">确定创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api/admin'
import { ElMessage } from 'element-plus'

const classesData = ref([])
const loading = ref(false)
const showAddDialog = ref(false)

const newClass = ref({
  class_id: '',
  class_name: '',
  department: '',
  grade: ''
})

const fetchClasses = async () => {
  loading.value = true
  try {
    const res = await adminApi.getClasses()
    classesData.value = res.data
  } catch (err) {
    ElMessage.error('无法连接到服务器 data channel')
  } finally {
    loading.value = false
  }
}

const handleCreate = async () => {
  try {
    await adminApi.createClass(newClass.value)
    ElMessage.success('班级创建成功')
    showAddDialog.value = false
    fetchClasses()
  } catch (err) {
    const errorMsg = err.response?.data?.error || err.response?.data?.detail || '拓扑注入失败，请检查参数唯一性或登录状态'
    ElMessage.error(errorMsg)
  }
}

const handleDelete = async (id) => {
  try {
    await adminApi.deleteClass(id)
    ElMessage.success('底层节点已被物理粉碎')
    fetchClasses()
  } catch (err) {
    ElMessage.error('强级联依赖锁定，权限拒绝')
  }
}

const viewClassStats = async (id) => {
  try {
    const res = await adminApi.getClassStats(id)
    ElMessage.success(`[${res.data.className}] 级数据探针捕获月度水流: ￥${res.data.stats.total || 0}`)
  } catch (err) {
    ElMessage.error('画像演算进程失效')
  }
}

onMounted(() => {
  fetchClasses()
})
</script>

<style scoped>
.admin-classes {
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
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-wrapper {
  flex: 1;
  padding: 8px 32px 32px 32px;
  overflow: hidden;
}

.mono-time {
  font-family: ui-monospace, SFMono-Regular, monospace;
  font-size: 0.95rem;
  color: var(--text-secondary);
}

.user-name {
  font-weight: 600;
  color: var(--text-primary);
}

/* 覆盖 Element UI 表格样式 */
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
}

:deep(.el-table__inner-wrapper::before) {
  display: none;
}

:deep(.glass-row:hover > td.el-table__cell) {
  background-color: rgba(0, 0, 0, 0.015) !important;
}
</style>
