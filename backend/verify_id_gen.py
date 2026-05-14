import sys
import os

# Set up Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
import django
django.setup()

from core.models import Class, Student

def test_id_gen(cid):
    class_obj = Class.objects.get(class_id=cid)
    last_student = Student.objects.filter(
        student_id__startswith=class_obj.class_id
    ).order_by('-student_id').first()
    
    if last_student:
        current_seq = int(last_student.student_id[-2:])
        new_seq = f"{current_seq + 1:02d}"
    else:
        new_seq = "01"
        
    new_id = f"{class_obj.class_id}{new_seq}"
    return new_id

print(f"Test Class 202401 -> Next ID: {test_id_gen('202401')}")

# Simulate one exists
s = Student.objects.create(student_id="20240101", name="测试学生", class_obj_id="202401")
print(f"Added 20240101. Test Class 202401 -> Next ID: {test_id_gen('202401')}")

# Cleanup test student
s.delete()
print("Cleanup done.")
