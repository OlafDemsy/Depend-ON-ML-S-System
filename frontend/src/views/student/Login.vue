<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ArrowRight, Fingerprint, Shield, GraduationCap, UserCircle } from 'lucide-vue-next'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const router = useRouter()
const auth = useAuthStore()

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
    const endpoint = '/api/student/login/'
    const data = { student_id: username.value, password: password.value }

    const res = await axios.post(endpoint, data)
    
    // 固化到 Pinia
    auth.setAuthStatus(res.data.access, 'student', res.data.user)

    setTimeout(() => {
      isLoading.value = false
      router.push('/student')
    }, 500)
    
  } catch (err) {
    isLoading.value = false
    ElMessage.error('登录失败：学号或密码错误')
  }
}
</script>

<template>
  <div class="login-container">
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
            <UserCircle class="logo-icon student" :size="32" />
          </div>
          <h1>校园消费服务</h1>
          <p>学生个人中心</p>
        </header>

        <form class="login-form" @submit.prevent="handleLogin">
          <div class="form-group">
            <label>学号</label>
            <div class="input-wrapper">
              <Shield :size="18" class="input-icon" />
              <input
                v-model="username"
                type="text"
                class="glass-input"
                placeholder="例如: 20240101"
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
                placeholder="请输入初始或已更改密码"
                required
              >
            </div>
          </div>

          <button type="submit" class="login-btn" :disabled="isLoading">
            <span v-if="!isLoading">立即登录</span>
            <span v-else class="loading-spin"></span>
            <ArrowRight v-if="!isLoading" :size="18" />
          </button>
        </form>

        <footer class="footer">
          <span style="display: block; margin-bottom: 8px;">没有账号？将由班主任在后台为您自动开户</span>
          <span>&copy; 2026 Student Insight AI</span>
        </footer>
      </div>
    </div>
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
    radial-gradient(circle at 70% 30%, rgba(52, 199, 89, 0.08), transparent 50%),
    radial-gradient(circle at 30% 70%, rgba(0, 122, 255, 0.05), transparent 40%);
  pointer-events: none;
}

.login-card {
  width: 100%;
  max-width: 440px;
  padding: 3.5rem;
  position: relative;
  z-index: 10;
  transition: all 0.2s var(--ease-damping);
  will-change: transform;
}

.login-card:not(:hover) {
  transition: all 0.6s var(--ease-damping);
}

.logo-section {
  text-align: center;
  margin-bottom: 3.5rem;
}

.logo-icon {
  color: var(--secondary-neon);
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
  border-color: var(--secondary-neon);
  box-shadow: 0 0 0 4px rgba(52, 199, 89, 0.1);
}

.login-btn {
  width: 100%;
  height: 56px;
  margin-top: 1rem;
  background: var(--secondary-neon);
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
  background: #28a745;
  transform: translateY(-2px);
  box-shadow: 0 12px 24px rgba(52, 199, 89, 0.3);
}

.login-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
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
