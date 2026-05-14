import request from './request'

export const studentApi = {
  getDashboard: () => request.get('/student/dashboard/'),
  getProfile: () => request.get('/student/profile/'),
  getPrediction: () => request.get('/student/prediction/'),
  getTransactions: (params) => request.get('/student/transactions/', { params }),
  recharge: (amount) => request.post('/student/recharge/', { amount }),
  changePassword: (password) => request.post('/student/change-password/', { password })
}
