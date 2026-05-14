import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()
from core.models import Admin, Teacher

print("Resetting passwords to '123456'...")

# Reset Admin
admin, created = Admin.objects.get_or_create(username='admin', defaults={'password': '123456'})
if not created:
    admin.password = '123456'
    admin.save()
print(f"Admin 'admin' password set to '123456'")

# Reset Teacher 0001
teacher = Teacher.objects.filter(teacher_id='0001').first()
if teacher:
    teacher.password = '123456'
    teacher.save()
    print(f"Teacher '0001' password set to '123456'")
else:
    print("Teacher 0001 not found!")

print("Done.")
