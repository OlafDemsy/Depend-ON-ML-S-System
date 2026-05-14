import os
import django
import sys

# Setup Django environment
sys.path.append(os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

from core.models import Student, DailyConsumption
from django.db.models import Count

def check_data():
    students = Student.objects.all()
    total_students = students.count()
    
    stats = Student.objects.annotate(daily_count=Count('daily_stats')).values('student_id', 'daily_count')
    
    students_with_data = [s for s in stats if s['daily_count'] > 0]
    students_with_enough_data = [s for s in stats if s['daily_count'] >= 14]
    
    print(f"Total students: {total_students}")
    print(f"Students with any daily data: {len(students_with_data)}")
    print(f"Students with >= 14 days of data (min for IF): {len(students_with_enough_data)}")
    
    print("\nSample (first 10):")
    for s in stats[:10]:
        print(f"Student {s['student_id']}: {s['daily_count']} days")

if __name__ == "__main__":
    check_data()
