import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/student-login',
    name: 'StudentLogin',
    component: () => import('@/views/student/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    component: () => import('@/layouts/Layout.vue'),
    meta: { requiresAuth: true },
    children: [
      // 管理员端
      { path: 'admin', name: 'AdminDash', component: () => import('@/views/admin/Dashboard.vue') },
      { path: 'admin/classes', component: () => import('@/views/admin/Classes.vue') },
      { path: 'admin/teachers', component: () => import('@/views/admin/Teachers.vue') },
      { path: 'admin/students', component: () => import('@/views/admin/Students.vue') },
      { path: 'admin/config', component: () => import('@/views/admin/Config.vue') },
      
      // 教师端
      { path: 'teacher', name: 'TeacherDash', component: () => import('@/views/teacher/Dashboard.vue') },
      { path: 'teacher/students', component: () => import('@/views/teacher/Students.vue') },
      { path: 'teacher/anomaly', component: () => import('@/views/teacher/AnomalyCenter.vue') },
      
      // 学生端
      { path: 'student', name: 'StudentDash', component: () => import('@/views/student/Dashboard.vue') },
      { path: 'student/billing', component: () => import('@/views/student/Billing.vue') }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫：处理未登录重定向
router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  
  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    next('/login')
  } else if (to.path === '/' && auth.isAuthenticated) {
    // 根据角色自动重定向到主页
    next(`/${auth.role}`)
  } else {
    next()
  }
})

export default router
