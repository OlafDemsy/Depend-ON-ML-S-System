<template>
  <div class="app-container">
    
    <!-- 左侧固定侧边栏 (适配新模板无边框逻辑) -->
    <aside class="sidebar-fixed">
      <div class="sidebar-header">
        <div class="logo-area">
          <div class="logo-box">
            <PieChartIcon class="logo-icon" :size="24" />
          </div>
          <h3>校园智能预警</h3>
        </div>
        
        <!-- 用户身份卡片 (更高级的设计) -->
        <div class="user-profile-card">
          <div class="avatar-glow">
            <div class="avatar">
              <UserIcon :size="20" />
            </div>
          </div>
          <div class="info">
            <p class="name">{{ auth.welcomeName }}</p>
            <div class="role-tag">
              <span class="dot"></span>
              {{ roleLabel }}: {{ auth.userDisplayId }}
            </div>
          </div>
        </div>
      </div>

      <!-- 动态菜单 -->
      <el-menu :default-active="route.path" router class="custom-menu">
        <!-- 管理员菜单 -->
        <template v-if="auth.role === 'admin'">
          <el-menu-item index="/admin"><BoxIcon class="menu-icon"/><span>全校看板</span></el-menu-item>
          <el-menu-item index="/admin/classes"><LayoutIcon class="menu-icon"/><span>班级管理</span></el-menu-item>
          <el-menu-item index="/admin/teachers"><UsersIcon class="menu-icon"/><span>教师分配</span></el-menu-item>
          <el-menu-item index="/admin/students"><UserIcon class="menu-icon"/><span>全部学生</span></el-menu-item>
          <el-menu-item index="/admin/config"><SettingsIcon class="menu-icon"/><span>AI 模型参数</span></el-menu-item>
        </template>

        <!-- 教师菜单 -->
        <template v-if="auth.role === 'teacher'">
          <el-menu-item index="/teacher"><BarChart3Icon class="menu-icon"/><span>数据看板</span></el-menu-item>
          <el-menu-item index="/teacher/students"><UsersIcon class="menu-icon"/><span>查看学生</span></el-menu-item>
          <el-menu-item index="/teacher/anomaly"><ShieldAlertIcon class="menu-icon"/><span>异常行为干预</span></el-menu-item>
        </template>

        <!-- 学生菜单 -->
        <template v-if="auth.role === 'student'">
          <el-menu-item index="/student"><WalletIcon class="menu-icon"/><span>个人中心</span></el-menu-item>
          <el-menu-item index="/student/billing"><ReceiptIcon class="menu-icon"/><span>账单与明细</span></el-menu-item>
        </template>
      </el-menu>

      <div class="sidebar-footer">
        <el-button link class="logout-btn" @click="handleLogout">
          <LogOutIcon :size="18" class="menu-icon"/> 退出系统
        </el-button>
      </div>
    </aside>

    <!-- 右侧动态内容区 -->
    <main class="main-content">
      <header class="page-header" v-if="auth.role !== 'student'">
        <div class="header-left">
          <h1 class="animate-fade-in">{{ welcomeText }}</h1>
          <div v-if="auth.role === 'teacher'" class="class-info-badge animate-fade-in">
             <span class="label">负责班级</span>
             <span class="content">{{ auth.managedClassesDisplay }}</span>
          </div>
        </div>
      </header>

      <div class="page-container animate-fade-in">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import { 
  PieChart as PieChartIcon, 
  User as UserIcon, 
  Box as BoxIcon, 
  Layout as LayoutIcon, 
  Users as UsersIcon, 
  BarChart3 as BarChart3Icon,
  Wallet as WalletIcon,
  Receipt as ReceiptIcon,
  LogOut as LogOutIcon,
  Settings as SettingsIcon,
  ShieldAlert as ShieldAlertIcon
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const roleLabel = computed(() => {
  if (auth.role === 'admin') return '超级管理员'
  if (auth.role === 'teacher') return '教师'
  return '学生'
})

const welcomeText = computed(() => {
  if (auth.role === 'admin') return '中央调度中心'
  if (auth.role === 'teacher') return `欢迎您 ${auth.welcomeName}老师`
  return '个人中心'
})

const handleLogout = () => {
  const isStudent = auth.role === 'student'
  auth.logout()
  ElMessage.success('已安全退出当前会话')
  router.push(isStudent ? '/student-login' : '/login')
}
</script>

<style scoped>
.sidebar-header {
  padding: 40px 24px;
}

.logo-area {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 48px;
}

.logo-box {
  width: 44px;
  height: 44px;
  background: var(--primary-gradient);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 16px rgba(0, 122, 255, 0.2);
}

.logo-icon { color: white; }

.logo-area h3 {
  font-size: 1.15rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

.user-profile-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  background: white;
  border-radius: 20px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.03);
  border: 1px solid rgba(0,0,0,0.02);
}

.avatar-glow {
  position: relative;
  padding: 2px;
  background: linear-gradient(135deg, #007AFF, #00C7BE);
  border-radius: 14px;
}

.avatar {
  background: white;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--primary-neon);
}

.info .name {
  font-weight: 700;
  font-size: 0.95rem;
  margin-bottom: 2px;
}

.role-tag {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.75rem;
  color: var(--text-secondary);
  font-weight: 600;
}

.role-tag .dot {
  width: 6px;
  height: 6px;
  background: #34c759;
  border-radius: 50%;
  box-shadow: 0 0 8px rgba(52, 199, 89, 0.5);
}

.custom-menu {
  padding: 0 8px;
}

.menu-icon {
  margin-right: 14px;
  width: 18px;
  height: 18px;
}

.sidebar-footer {
  margin-top: auto;
  padding: 32px 24px;
}

.logout-btn {
  width: 100%;
  padding: 24px 0;
  border-radius: 14px;
  color: var(--text-secondary);
  font-weight: 700;
  background: rgba(0,0,0,0.02);
}

.logout-btn:hover {
  color: var(--danger-neon);
  background: rgba(255, 59, 48, 0.05);
}

/* 页面头部定义 */
.page-header {
  margin-bottom: 3rem;
}

.header-left h1 {
  font-size: 2.25rem;
  font-weight: 800;
  letter-spacing: -0.04em;
  color: var(--text-primary);
  margin-bottom: 12px;
}

.class-info-badge {
  display: inline-flex;
  align-items: center;
  background: white;
  padding: 6px 16px;
  border-radius: 100px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.03);
  border: 1px solid rgba(0,0,0,0.02);
  gap: 12px;
}

.class-info-badge .label {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.class-info-badge .content {
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--primary-neon);
}

/* 路由转场动画 */
.page-fade-enter-active,
.page-fade-leave-active {
  transition: all 0.4s var(--ease-damping);
}
.page-fade-enter-from {
  opacity: 0;
  transform: translateY(10px);
}
.page-fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
