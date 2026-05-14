<template>
  <div class="admin-teachers animate-fade-in">
    <div class="glass flex-container">
      <header class="card-header border-bottom">
        <h3>教职工账户管理</h3>
        <el-button type="primary" class="add-btn" @click="openCreateDialog" round>
          添加新教师
        </el-button>
      </header>

      <div class="table-wrapper" v-loading="loading">
        <el-table 
          :data="teachersData" 
          style="width: 100%" 
          class="fluid-table"
          height="100%"
          :row-class-name="'glass-row'"
        >
          <el-table-column prop="teacher_id" label="教工号" width="160">
            <template #default="scope">
              <span class="mono-time">{{ scope.row.teacher_id }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="姓名" width="160">
            <template #default="scope">
              <span class="user-name">{{ scope.row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="password" label="登录密码" width="140">
            <template #default>
              <span class="password-mask">******</span>
            </template>
          </el-table-column>
          <el-table-column label="负责班级">
            <template #default="scope">
              <el-tag 
                v-for="cls in scope.row.managed_classes" 
                :key="cls.class_id"
                class="class-tag"
                effect="plain"
                round
              >
                {{ cls.class_name }}
              </el-tag>
              <span v-if="!scope.row.managed_classes || scope.row.managed_classes.length === 0" class="sub-text">
                未分配班级
              </span>
            </template>
          </el-table-column>
          <el-table-column label="系统操作" width="220" align="right">
            <template #default="scope">
              <el-button size="small" type="primary" plain round @click="openEditDialog(scope.row)">
                编辑
              </el-button>
              <el-popconfirm title="确定要注销此教师账户并解除班级关联吗？" @confirm="handleDelete(scope.row.teacher_id)">
                <template #reference>
                  <el-button size="small" type="danger" round>注销账户</el-button>
                </template>
              </el-popconfirm>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- 教师操作模态框 (新增/修改) -->
    <el-dialog 
      v-model="showDialog" 
      :title="isEdit ? '编辑教师信息' : '添加教师'" 
      width="450px" 
      custom-class="glass"
    >
      <el-form label-position="top">
        <el-form-item label="教工号 (唯一 ID)" v-if="!isEdit">
          <el-input v-model="formTeacher.teacher_id" placeholder="例如: 102001" />
        </el-form-item>
        <el-form-item label="教工号 (唯一 ID)" v-else>
          <el-input v-model="formTeacher.teacher_id" disabled />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="formTeacher.name" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item label="登录密码" v-if="!isEdit">
          <el-input v-model="formTeacher.password" placeholder="默认密码: 123456" />
        </el-form-item>
        <el-form-item label="分配负责班级">
          <el-select 
            v-model="formTeacher.managed_classes" 
            multiple 
            placeholder="请选择班级"
            style="width: 100%"
          >
            <el-option
              v-for="item in allAvailableClasses"
              :key="item.class_id"
              :label="item.class_name"
              :value="item.class_id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { adminApi } from '@/api/admin'
import { ElMessage } from 'element-plus'

const teachersData = ref([])
const allAvailableClasses = ref([])
const loading = ref(false)
const showDialog = ref(false)
const isEdit = ref(false)

const formTeacher = ref({
  teacher_id: '',
  name: '',
  password: '',
  managed_classes: []
})

const fetchTeachers = async () => {
  loading.value = true
  try {
    const res = await adminApi.getTeachers()
    teachersData.value = res.data
  } catch (err) {
    ElMessage.error('获取教师列表失败')
  } finally {
    loading.value = false
  }
}

const fetchAvailableClasses = async (teacherId = null) => {
  try {
    // 关键逻辑：获取“未被占用”或“当前正在编辑的老师已占用”的班级
    const res = await adminApi.getAvailableClasses(teacherId)
    allAvailableClasses.value = res.data
  } catch (err) {
    ElMessage.error('获取可用班级列表失败')
  }
}

const openCreateDialog = () => {
  isEdit.value = false
  formTeacher.value = { teacher_id: '', name: '', password: '123456', managed_classes: [] }
  fetchAvailableClasses()
  showDialog.value = true
}

const openEditDialog = (row) => {
  isEdit.value = true
  formTeacher.value = { 
    teacher_id: row.teacher_id, 
    name: row.name, 
    managed_classes: row.managed_classes.map(c => c.class_id)
  }
  fetchAvailableClasses(row.teacher_id)
  showDialog.value = true
}

const handleSubmit = async () => {
  try {
    if (isEdit.value) {
      await adminApi.updateTeacher(formTeacher.value.teacher_id, formTeacher.value)
      ElMessage.success('教师信息已更新')
    } else {
      await adminApi.createTeacher(formTeacher.value)
      ElMessage.success('教师账户已成功添加')
    }
    showDialog.value = false
    fetchTeachers()
  } catch (err) {
    ElMessage.error(isEdit.value ? '更新失败' : '添加失败，教工号冲突或输入有误')
  }
}

const handleDelete = async (id) => {
  try {
    await adminApi.deleteTeacher(id)
    ElMessage.success('已解除节点挂载并销毁生命周期')
    fetchTeachers()
  } catch (err) {
    ElMessage.error('操作不被许可')
  }
}

onMounted(() => fetchTeachers())
</script>

<style scoped>
.admin-teachers {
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

.password-mask {
  font-family: ui-monospace, monospace;
  color: #c7c7cc;
}

.class-tag {
  margin-right: 8px;
  background-color: rgba(0, 122, 255, 0.05);
  border: 1px solid rgba(0, 122, 255, 0.2);
  color: #007aff;
  font-weight: 600;
}

.sub-text {
  color: var(--text-secondary);
  font-size: 0.85rem;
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
