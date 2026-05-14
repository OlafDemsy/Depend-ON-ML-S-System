from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AdminLoginView, AdminDashboardView, ClassViewSet, 
    TeacherViewSet, StudentViewSet, SystemConfigViewSet, 
    SystemLogViewSet, TeacherLoginView, TeacherChangePasswordView,
    TeacherDashboardView, TeacherStudentViewSet, TeacherPovertyListView,
    StudentLoginView, StudentChangePasswordView, StudentDashboardView,
    StudentRechargeView, StudentProfileView, StudentPredictionView,
    StudentTransactionViewSet, TaskTriggerView
)

router = DefaultRouter()
router.register(r'classes', ClassViewSet, basename='class')
router.register(r'teachers', TeacherViewSet, basename='teacher')
router.register(r'students', StudentViewSet, basename='student')
router.register(r'teacher/students', TeacherStudentViewSet, basename='teacher-student')
router.register(r'student/transactions', StudentTransactionViewSet, basename='student-transaction')
router.register(r'config', SystemConfigViewSet, basename='config')
router.register(r'logs', SystemLogViewSet, basename='log')

urlpatterns = [
    path('admin/login/', AdminLoginView.as_view(), name='admin-login'),
    path('admin/dashboard/', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('admin/run-tasks/', TaskTriggerView.as_view(), name='admin-run-tasks'),
    path('teacher/login/', TeacherLoginView.as_view(), name='teacher-login'),
    path('teacher/change-password/', TeacherChangePasswordView.as_view(), name='teacher-change-password'),
    path('teacher/dashboard/', TeacherDashboardView.as_view(), name='teacher-dashboard'),
    path('teacher/poverty-list/', TeacherPovertyListView.as_view(), name='teacher-poverty-list'),
    path('student/login/', StudentLoginView.as_view(), name='student-login'),
    path('student/change-password/', StudentChangePasswordView.as_view(), name='student-change-password'),
    path('student/dashboard/', StudentDashboardView.as_view(), name='student-dashboard'),
    path('student/recharge/', StudentRechargeView.as_view(), name='student-recharge'),
    path('student/profile/', StudentProfileView.as_view(), name='student-profile'),
    path('student/prediction/', StudentPredictionView.as_view(), name='student-prediction'),
    path('', include(router.urls)),
]
