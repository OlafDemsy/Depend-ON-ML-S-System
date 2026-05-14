<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Fingerprint, Shield, GraduationCap } from 'lucide-vue-next'

import { authApi } from '../../api/service'

const router = useRouter()
const role = ref('teacher')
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

const getLandingPath = (userRole) => {
  if (userRole === 'admin') return '/admin/dashboard'
  return '/teacher/home'
}

const handleLogin = async () => {
  if (!username.value || !password.value) return

  isLoading.value = true

  try {
    const res = await authApi.login({
      username: username.value,
      password: password.value
    })

    localStorage.setItem('token', res.access)
    localStorage.setItem('refresh', res.refresh)
    localStorage.setItem('userInfo', JSON.stringify({
      name: res.full_name,
      id: res.employee_id,
      role: res.role,
      className: res.class_name || '全校管理',
      department: res.department
    }))

    setTimeout(() => {
      isLoading.value = false
      router.push(getLandingPath(res.role))
    }, 500)
  } catch {
    isLoading.value = false
    alert(role.value === 'admin' ? '管理员登录失败，请检查账号或密码。' : '教师登录失败，请检查账号或密码。')
  }
}
</script>

<template>
  <div class="login-container">
    <div class="ethereal-bg"></div>

    <div
      ref="card"
      class="glass login-card"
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
            <label>账号</label>
            <div class="input-wrapper">
              <Shield :size="18" class="input-icon" />
              <input
                v-model="username"
                type="text"
                class="glass-input"
                :placeholder="role === 'admin' ? '请输入管理员账号' : '请输入教师账号'"
                required
              >
            </div>
          </div>

          <div class="form-group">
            <label>密码</label>
            <div class="input-wrapper">
              <Fingerprint :size="18" class="input-icon" />
              <input
                v-model="password"
                type="password"
                class="glass-input"
                placeholder="请输入密码"
                required
              >
            </div>
          </div>

          <button type="submit" class="login-btn" :disabled="isLoading">
            <span v-if="!isLoading">{{ role === 'admin' ? '进入管理后台' : '进入教师首页' }}</span>
            <span v-else class="loading-spin"></span>
            <ArrowRight v-if="!isLoading" :size="18" />
          </button>
        </form>

        <footer class="footer">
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
  background-image: url('../../assets/login-bg-new.png');
  background-size: cover;
  background-position: center;
  padding: 20px;
}

.ethereal-bg {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at top right, rgba(255, 255, 255, 0.4), transparent);
  pointer-events: none;
}

.login-card {
  width: 100%;
  max-width: 440px;
  padding: 3.5rem;
  border-radius: 40px;
  position: relative;
  z-index: 10;
  transition: all 0.5s var(--ease-damping);
}

.logo-section {
  text-align: center;
  margin-bottom: 2.5rem;
}

.logo-icon {
  color: var(--color-primary);
  margin-bottom: 1rem;
}

.logo-section h1 {
  font-size: 2rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}

.logo-section p {
  color: var(--text-secondary);
  font-size: 0.95rem;
}

.form-group {
  margin-bottom: 1.5rem;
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
  transition: all 0.3s var(--ease-damping);
}

.glass-input:focus {
  outline: none;
  background: white;
  border-color: #007AFF;
  box-shadow: 0 0 0 4px rgba(0, 122, 255, 0.1);
}

.login-btn {
  width: 100%;
  height: 56px;
  margin-top: 1rem;
  background: #007AFF;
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
  transition: all 0.4s var(--ease-damping);
}

.role-toggle button.active {
  color: var(--text-primary);
  transform: scale(1.1);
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
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 480px) {
  .login-card {
    padding: 2.5rem 2rem;
    border-radius: 32px;
  }

  .logo-section h1 {
    font-size: 1.75rem;
  }
}
</style>
