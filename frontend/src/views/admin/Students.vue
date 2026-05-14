<template>
  <div class="admin-students animate-fade-in">
    <div class="glass flex-container">
      <header class="card-header border-bottom">
        <h3>全校学生学籍库</h3>
        <p class="sub-text">目前按班级归档显示。点击班级标题可展开该班级下的具体学生画像信息。</p>
      </header>

      <div class="scroll-wrapper" v-loading="loading">
        <el-collapse v-model="activeNames" class="custom-collapse">
          <el-collapse-item 
            v-for="group in groupedStudents" 
            :key="group.class_id" 
            :name="group.class_id"
          >
            <template #title>
              <div class="group-header">
                <div class="class-info">
                  <span class="class-id-tag">{{ group.class_id }}</span>
                  <span class="class-name-text">{{ group.class_name }}</span>
                </div>
                <div class="class-meta">
                  <span class="dept-text">{{ group.department }}</span>
                  <el-tag size="small" effect="dark" round class="count-tag">{{ group.student_count }} 人</el-tag>
                </div>
              </div>
            </template>

            <div class="nested-table-wrapper">
              <el-table 
                :data="group.students" 
                style="width: 100%" 
                class="fluid-table"
                :row-class-name="'glass-row'"
              >
                <el-table-column prop="student_id" label="学号" width="160">
                  <template #default="scope">
                    <span class="mono-time">{{ scope.row.student_id }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="name" label="姓名" width="140">
                  <template #default="scope">
                    <span class="user-name">{{ scope.row.name }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="monthly_budget" label="本月剩余额度 (¥)" align="right" width="200">
                  <template #default="scope">
                    <span class="money-text">{{ parseFloat(scope.row.monthly_budget).toFixed(2) }}</span>
                  </template>
                </el-table-column>
                <el-table-column prop="password" label="基础档案密码">
                  <template #default>
                    <span class="password-mask">已加密锁定</span>
                  </template>
                </el-table-column>
                <el-table-column label="操作" align="right" width="150">
                  <template #default="scope">
                    <el-popconfirm title="确定要永久移除此学号的全部数据吗？" @confirm="handleDelete(scope.row.student_id)">
                      <template #reference>
                        <el-button size="small" type="danger" link>物理移除</el-button>
                      </template>
                    </el-popconfirm>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-collapse-item>
        </el-collapse>

        <el-empty v-if="!loading && groupedStudents.length === 0" description="暂无已同步的班级数据" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api/admin'
import { ElMessage } from 'element-plus'

const groupedStudents = ref([])
const loading = ref(false)
const activeNames = ref([])

const fetchGroupedData = async () => {
  loading.value = true
  try {
    const res = await adminApi.getGroupedStudents()
    groupedStudents.value = res.data
    // 默认展开第一个班级
    if (res.data.length > 0) {
      activeNames.value = [res.data[0].class_id]
    }
  } catch (err) {
    ElMessage.error('无法从引擎拉取聚合学籍流')
  } finally {
    loading.value = false
  }
}

const handleDelete = async (id) => {
  try {
    await adminApi.deleteStudent(id)
    ElMessage.success('学籍节点已被成功移除')
    fetchGroupedData()
  } catch (err) {
    ElMessage.error('移除操作被系统防火墙拒绝')
  }
}

onMounted(() => fetchGroupedData())
</script>

<style scoped>
.admin-students {
  height: calc(100vh - 120px);
}

.flex-container {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.card-header.border-bottom {
  padding: 24px 32px;
  border-bottom: 1px solid rgba(0,0,0,0.04);
}

.sub-text {
  color: var(--text-secondary);
  font-size: 0.85rem;
  margin-top: 6px;
}

.scroll-wrapper {
  flex: 1;
  padding: 20px 32px;
  overflow-y: auto;
}

/* 自定义折叠面板样式 */
.custom-collapse {
  border: none !important;
  --el-collapse-header-bg-color: transparent;
  --el-collapse-content-bg-color: transparent;
  --el-collapse-border-color: rgba(0,0,0,0.04);
}

:deep(.el-collapse-item__header) {
  height: auto;
  padding: 16px 20px;
  border-radius: 12px;
  margin-bottom: 8px;
  background: rgba(255, 255, 255, 0.4) !important;
  border: 1px solid rgba(255, 255, 255, 0.5) !important;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

:deep(.el-collapse-item__header.is-active) {
  border-bottom-left-radius: 0;
  border-bottom-right-radius: 0;
  margin-bottom: 0;
  background: rgba(255, 255, 255, 0.6) !important;
}

:deep(.el-collapse-item__wrap) {
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-top: none;
  border-radius: 0 0 12px 12px;
  background: rgba(255, 255, 255, 0.2) !important;
  margin-bottom: 12px;
}

.group-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  padding-right: 12px;
}

.class-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.class-id-tag {
  font-family: ui-monospace, monospace;
  background: var(--primary-neon);
  color: white;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 0.8rem;
  font-weight: 700;
}

.class-name-text {
  font-weight: 600;
  color: var(--text-primary);
  font-size: 1rem;
}

.class-meta {
  display: flex;
  align-items: center;
  gap: 16px;
}

.dept-text {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.count-tag {
  background: rgba(0, 122, 255, 0.1) !important;
  color: #007aff !important;
  border: none !important;
}

.nested-table-wrapper {
  padding: 0 20px 20px 20px;
}

.mono-time {
  font-family: ui-monospace, monospace;
  color: var(--text-secondary);
}

.user-name {
  font-weight: 600;
}

.money-text {
  font-family: ui-monospace, monospace;
  font-weight: 700;
  color: #34c759;
}

.password-mask {
  color: #c7c7cc;
}

/* 表格内透明处理 */
:deep(.fluid-table) {
  --el-table-bg-color: transparent;
  --el-table-tr-bg-color: transparent;
  background-color: transparent !important;
}

:deep(.fluid-table th.el-table__cell) {
  background-color: transparent !important;
  font-weight: 600;
  color: var(--text-secondary);
}
</style>
