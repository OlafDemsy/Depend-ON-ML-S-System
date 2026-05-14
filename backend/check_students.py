import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()
from core.models import Student, TeacherClass, Teacher

print("Checking data integrity...")
total_students = Student.objects.count()
print(f"Total Students: {total_students}")

t = Teacher.objects.filter(teacher_id='0001').first()
if t:
    managed_class_ids = TeacherClass.objects.filter(teacher=t).values_list('class_obj_id', flat=True)
    print(f"Teacher {t.name} (0001) manages classes: {list(managed_class_ids)}")
    
    students_in_managed = Student.objects.filter(class_obj_id__in=managed_class_ids).count()
    print(f"Students in managed classes: {students_in_managed}")
else:
    print("Teacher 0001 not found")
