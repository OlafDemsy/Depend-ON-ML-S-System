import request from './request'

export const adminApi = {
  // 1. 获取全校宏观大盘
  getDashboard: () => request.get('/admin/dashboard/'),
  
  // 2. 班级管理
  getClasses: () => request.get('/classes/'),
  getClassStats: (id) => request.get(`/classes/${id}/stats/`),
  createClass: (data) => request.post('/classes/', data),
  deleteClass: (id) => request.delete(`/classes/${id}/`),
  
  // 3. 教师管理
  getTeachers: () => request.get('/teachers/'),
  getAvailableClasses: (teacherId = null) => request.get('/teachers/available-classes/', { params: { for_teacher: teacherId } }),
  createTeacher: (data) => request.post('/teachers/', data),
  updateTeacher: (id, data) => request.patch(`/teachers/${id}/`, data),
  deleteTeacher: (id) => request.delete(`/teachers/${id}/`),
  
  // 4. 学生管理
  getStudents: () => request.get('/students/'),
  getGroupedStudents: () => request.get('/students/grouped/'),
  deleteStudent: (id) => request.delete(`/students/${id}/`),

  // 5. AI 系统配置中心
  getConfigs: () => request.get('/config/'),
  updateConfig: (id, data) => request.patch(`/config/${id}/`, data),
  
  // 6. 系统审计与任务
  getLogs: (params) => request.get('/logs/', { params }),
  triggerTasks: (type = 'daily') => request.post('/admin/run-tasks/', { type })
}
