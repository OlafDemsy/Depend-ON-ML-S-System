import jwt
from django.http import JsonResponse
from django.conf import settings
from functools import wraps
from rest_framework import status
from .models import Admin, Teacher, Student

def admin_auth_required(view_func):
    """针对管理员表的 JWT 鉴权"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header or not auth_header.startswith('Bearer '):
            return JsonResponse({'error': '未提供认证 Token'}, status=status.HTTP_401_UNAUTHORIZED)
        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            user_id = payload.get('user_id')
            if not Admin.objects.filter(id=user_id).exists():
                return JsonResponse({'error': '账号不存在'}, status=status.HTTP_403_FORBIDDEN)
            request.admin_user = Admin.objects.get(id=user_id)
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Token verification failed for admin: {e}")
            return JsonResponse({'error': f'Token 验证失败: {str(e)}'}, status=status.HTTP_401_UNAUTHORIZED)
        return view_func(request, *args, **kwargs)
    return wrapper

def teacher_auth_required(view_func):
    """针对教师表的 JWT 鉴权"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header or not auth_header.startswith('Bearer '):
            return JsonResponse({'error': '未提供认证 Token'}, status=status.HTTP_401_UNAUTHORIZED)
        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            teacher_id = payload.get('teacher_id')
            if not Teacher.objects.filter(teacher_id=teacher_id).exists():
                return JsonResponse({'error': '教师账号不存在'}, status=status.HTTP_403_FORBIDDEN)
            request.teacher_user = Teacher.objects.get(teacher_id=teacher_id)
        except Exception:
            return JsonResponse({'error': 'Token 验证失败'}, status=status.HTTP_401_UNAUTHORIZED)
        return view_func(request, *args, **kwargs)
    return wrapper

def student_auth_required(view_func):
    """针对学生表的 JWT 鉴权"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if not auth_header or not auth_header.startswith('Bearer '):
            return JsonResponse({'error': '未提供认证 Token'}, status=status.HTTP_401_UNAUTHORIZED)
        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            student_id = payload.get('student_id')
            if not Student.objects.filter(student_id=student_id).exists():
                return JsonResponse({'error': '学生账号不存在'}, status=status.HTTP_403_FORBIDDEN)
            request.student_user = Student.objects.get(student_id=student_id)
        except Exception:
            return JsonResponse({'error': 'Token 验证失败'}, status=status.HTTP_401_UNAUTHORIZED)
        return view_func(request, *args, **kwargs)
    return wrapper
