<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ArrowRight, Fingerprint, Shield, GraduationCap } from 'lucide-vue-next'
import { ElMessage } from 'element-plus'
import axios from 'axios'
import { teacherApi } from '@/api/teacher'

const router = useRouter()
const auth = useAuthStore()

const role = ref('teacher')
const showPasswordModal = ref(false)
const newPassword = ref('')
const confirmPassword = ref('')
const isChanging = ref(false)
const username = ref('')
const password = ref('')
const isLoading = ref(false)
const card = ref(null)
const tilt = ref({ x: 0, y: 0 })

const handleMouseMove = (event) => {
  if (!card.value) return
  const rect = card.value.getBoundingClientRect()
  const x = (event.clientX - rect.left) / rect.width - 0.5
  const y = (event.clientY - rect.top) / rect.height - 0.5
  tilt.value = { x: x * 10, y: y * -10 }
}

const resetTilt = () => {
  tilt.value = { x: 0, y: 0 }
}

const handleLogin = async () => {
  if (!username.value || !password.value) return

  isLoading.value = true

  try {
    let endpoint = ''
    let data = {}
    
    if (role.value === 'teacher') {
      endpoint = '/api/teacher/login/'
      data = { teacher_id: username.value, password: password.value }
    } else if (role.value === 'admin') {
      endpoint = '/api/admin/login/'
      data = { username: username.value, password: password.value }
    }

    const res = await axios.post(endpoint, data)
    
    // 同步到我们稳定的 Pinia Store体系中
    auth.setAuthStatus(res.data.access, role.value, res.data.user)

    // 针对教师端：检查是否为初次登录（使用默认密码）
    if (role.value === 'teacher' && res.data.is_first_login) {
      isLoading.value = false
      showPasswordModal.value = true
      return
    }

    setTimeout(() => {
      isLoading.value = false
      if (role.value === 'admin') router.push('/admin')
      else router.push('/teacher')
    }, 500)
    
  } catch (err) {
    isLoading.value = false
    ElMessage.error(role.value === 'admin' ? '登录失败：管理员账号或密码错误' : '登录失败：教师工号或密码错误')
  }
}

const submitNewPassword = async () => {
  if (newPassword.value.length < 6) {
    ElMessage.warning('新密码长度不能小于 6 位')
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    ElMessage.error('两次输入的密码不一致')
    return
  }
  
  isChanging.value = true
  try {
    await teacherApi.changePassword(newPassword.value)
    ElMessage.success('密码修改成功，欢迎进入系统！')
    showPasswordModal.value = false
    router.push('/teacher')
  } catch (err) {
    ElMessage.error('密码修改失败，请重试')
  } finally {
    isChanging.value = false
  }
}
</script>

<template>
  <div class="login-container">
    <!-- 动态辐射渐变背景替代缺少的图片资源 -->
    <div class="ethereal-bg"></div>

    <div
      ref="card"
      class="glass login-card animate-fade-in"
      :style="{ transform: `perspective(1000px) rotateX(${tilt.y}deg) rotateY(${tilt.x}deg)` }"
      @mousemove="handleMouseMove"
      @mouseleave="resetTilt"
    >
      <div class="card-inner">
        <header class="logo-section">
          <div class="brand-badge">
            <Fingerprint v-if="role === 'admin'" class="logo-icon admin" :size="32" />
            <GraduationCap v-else class="logo-icon teacher" :size="32" />
          </div>
          <h1>校园消费洞察平台</h1>
          <p>数据驱动，帮助教师与管理员快速掌握全局情况</p>
        </header>

        <div class="role-toggle">
          <button :class="{ active: role === 'teacher' }" @click="role = 'teacher'">
            教师端
          </button>
          <div class="divider"></div>
          <button :class="{ active: role === 'admin' }" @click="role = 'admin'">
            管理端
          </button>
        </div>

        <form class="login-form" @submit.prevent="handleLogin">
          <div class="form-group">
            <label>登录账号</label>
            <div class="input-wrapper">
              <Shield :size="18" class="input-icon" />
              <input
                v-model="username"
                type="text"
                class="glass-input"
                :placeholder="role === 'admin' ? '请输入系统管理员账号' : '请输入教师工号'"
                required
              >
            </div>
          </div>

          <div class="form-group">
            <label>登录密码</label>
            <div class="input-wrapper">
              <Fingerprint :size="18" class="input-icon" />
              <input
                v-model="password"
                type="password"
                class="glass-input"
                placeholder="请输入登录密码"
                required
              >
            </div>
          </div>

          <button type="submit" class="login-btn" :disabled="isLoading">
            <span v-if="!isLoading">{{ role === 'admin' ? '管理员登录' : '教师端登录' }}</span>
            <span v-else class="loading-spin"></span>
            <ArrowRight v-if="!isLoading" :size="18" />
          </button>
        </form>

        <footer class="footer">
          <span>&copy; 2026 Admin & Teacher Gateway</span>
        </footer>
      </div>
    </div>

    <!-- 教师首次登录强制修改密码弹窗 -->
    <el-dialog 
      v-model="showPasswordModal" 
      title="安全提示：请修改初始密码" 
      width="400px" 
      :close-on-click-modal="false" 
      :show-close="false"
      custom-class="glass"
      align-center
    >
      <div style="margin-bottom: 20px; font-size: 0.9rem; color: #86868b; line-height: 1.5;">
        检测到您正在使用系统分配的默认密码。为了您的账号安全，请在进入仪表盘前设置新的专属密码。
      </div>
      <div class="form-group" style="margin-bottom: 1rem;">
        <label>新密码</label>
        <el-input v-model="newPassword" type="password" placeholder="请输入新密码（至少 6 位）" show-password></el-input>
      </div>
      <div class="form-group" style="margin-bottom: 1.5rem;">
        <label>确认新密码</label>
        <el-input v-model="confirmPassword" type="password" placeholder="请再次输入新密码" show-password></el-input>
      </div>
      <template #footer>
        <el-button type="primary" :loading="isChanging" @click="submitNewPassword" style="width: 100%; border-radius: 8px;">
          确认修改并进入系统
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
  background-color: var(--bg-color);
  padding: 20px;
}

.ethereal-bg {
  position: absolute;
  inset: 0;
  background: 
    radial-gradient(circle at 80% 20%, rgba(0, 122, 255, 0.1), transparent 40%),
    radial-gradient(circle at 20% 80%, rgba(88, 86, 214, 0.08), transparent 40%);
  pointer-events: none;
}

.login-card {
  width: 100%;
  max-width: 440px;
  padding: 3.5rem;
  /* border-radius 继承自全局 .glass */
  position: relative;
  z-index: 10;
  transition: all 0.2s var(--ease-damping);
  will-change: transform;
}

/* 当鼠标离开时的恢复时间 */
.login-card:not(:hover) {
  transition: all 0.6s var(--ease-damping);
}

.logo-section {
  text-align: center;
  margin-bottom: 2.5rem;
}

.logo-icon {
  color: var(--primary-neon);
  margin-bottom: 1rem;
}

.logo-section h1 {
  font-size: 2rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
  margin-bottom: 8px;
}

.logo-section p {
  color: var(--text-secondary);
  font-size: 0.95rem;
}

.form-group {
  margin-bottom: 1.5rem;
}
.form-group label {
  display: block;
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
  margin-left: 4px;
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 1.2rem;
  color: var(--text-secondary);
}

.glass-input {
  width: 100%;
  height: 56px;
  padding: 0 1.5rem 0 3.2rem;
  background: rgba(255, 255, 255, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 18px;
  font-family: inherit;
  font-size: 1rem;
  color: var(--text-primary);
  transition: all 0.4s var(--ease-damping);
}

.glass-input:focus {
  outline: none;
  background: white;
  border-color: var(--primary-neon);
  box-shadow: 0 0 0 4px rgba(0, 122, 255, 0.1);
}

.login-btn {
  width: 100%;
  height: 56px;
  margin-top: 1rem;
  background: var(--primary-neon);
  color: white;
  border: none;
  border-radius: 18px;
  font-size: 1.1rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  transition: all 0.4s var(--ease-damping);
}

.login-btn:hover:not(:disabled) {
  background: #0062CC;
  transform: translateY(-2px);
  box-shadow: 0 12px 24px rgba(0, 122, 255, 0.3);
}

.login-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.role-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 2rem;
  gap: 1rem;
}

.role-toggle button {
  background: none;
  border: none;
  font-family: inherit;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text-secondary);
  cursor: pointer;
}

.role-toggle button.active {
  color: var(--text-primary);
  transform: scale(1.1);
  font-weight: 700;
}

.divider {
  width: 1px;
  height: 14px;
  background: rgba(0, 0, 0, 0.1);
}

.footer {
  margin-top: 3rem;
  text-align: center;
  font-size: 0.75rem;
  color: var(--text-secondary);
  opacity: 0.6;
}

.loading-spin {
  width: 20px;
  height: 20px;
  border: 2px solid white;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
