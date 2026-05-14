import { defineStore } from 'pinia'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    role: localStorage.getItem('role') || '', // admin, teacher, student
    user: JSON.parse(localStorage.getItem('user')) || null
    // user 对象包含: name, id (teacher_id/student_id/admin_id), managed_classes 等
  }),
  
  getters: {
    isAuthenticated: (state) => !!state.token,
    welcomeName: (state) => state.user ? state.user.name : '用户',
    userDisplayId: (state) => {
      if (!state.user) return ''
      return state.user.teacher_id || state.user.student_id || state.user.username || state.user.id
    },
    managedClassesDisplay: (state) => {
      if (state.role === 'teacher' && state.user?.managed_classes) {
        const classes = state.user.managed_classes.map(c => c.class_name)
        if (classes.length > 3) {
          return classes.slice(0, 3).join('、') + ` 等${classes.length}个班级`
        }
        return classes.join('、')
      }
      return ''
    }
  },
  
  actions: {
    setAuthStatus(token, role, userData) {
      this.token = token
      this.role = role
      this.user = userData
      localStorage.setItem('token', token)
      localStorage.setItem('role', role)
      localStorage.setItem('user', JSON.stringify(userData))
    },
    logout() {
      this.token = ''
      this.role = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('role')
      localStorage.removeItem('user')
    }
  }
})
