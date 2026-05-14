import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()
from core.models import Student, DailyConsumption

students = Student.objects.all()
total = students.count()
with_records = 0
no_records = []

for s in students:
    if DailyConsumption.objects.filter(student=s).exists():
        with_records += 1
    else:
        no_records.append(s.student_id)

print(f"Total Students: {total}")
print(f"Students with DailyConsumption records: {with_records}")
if no_records:
    print(f"Students without records: {no_records[:10]}...")
else:
    print("All students have records.")
