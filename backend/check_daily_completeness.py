import os
import django
from datetime import timedelta
from django.utils import timezone
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()
from core.models import Student, DailyConsumption

now = timezone.now().date()
start_date = now - timedelta(days=150)
total_days_expected = 150

students = Student.objects.all()
print(f"Checking {students.count()} students for the last {total_days_expected} days (from {start_date} to {now})...")

results = []
for s in students:
    count = DailyConsumption.objects.filter(student=s, date__gte=start_date, date__lte=now).count()
    if count < total_days_expected:
        results.append((s.student_id, s.name, count))

if not results:
    print("Success: Every student has data for every day in the last 150 days.")
else:
    print(f"Found {len(results)} students with missing days:")
    for sid, name, count in results[:10]:
        print(f"  Student {sid} ({name}): only {count}/{total_days_expected} days")
    if len(results) > 10:
        print("  ...")
