import request from './request'

export const teacherApi = {
  // 1. 获取本班宏观大盘
  getDashboard: () => request.get('/teacher/dashboard/'),
  
  // 2. 管辖学生池管理
  getStudents: () => request.get('/teacher/students/'),
  createStudent: (data) => request.post('/teacher/students/', data),
  updateStudent: (id, data) => request.put(`/teacher/students/${id}/`, data),
  deleteStudent: (id) => request.delete(`/teacher/students/${id}/`),
  
  // 3. 提取单个学生的长周期消费分析断言
  getStudentDetails: (id) => request.get(`/teacher/students/${id}/details_with_anomaly/`),
  
  // 4. 重大异常预警审批流
  getAlerts: () => request.get('/teacher/poverty-list/'),
  processAlert: (student_id, alert_id) => request.post(`/teacher/students/${student_id}/handle-alert/`, { alert_id }),
  submitIntervention: (student_id, data) => request.post(`/teacher/students/${student_id}/submit-intervention/`, data),
  
  // 5. 账号安全
  changePassword: (password) => request.post('/teacher/change-password/', { password })
}
