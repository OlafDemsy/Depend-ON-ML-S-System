import sys
import os
import random

# Set up Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
import django
django.setup()

from core.models import Class, Student

# Common Chinese names components
surnames = ["张", "王", "李", "赵", "陈", "刘", "周", "吴", "徐", "孙", "马", "郭", "林", "胡", "何"]
names = ["明", "华", "强", "丽", "芳", "杰", "超", "伟", "娟", "敏", "勇", "军", "平", "波", "辉", "倩", "莹"]

def generate_name():
    return random.choice(surnames) + random.choice(names) + (random.choice(names) if random.random() > 0.5 else "")

classes = Class.objects.all()
total_created = 0

print(f"Starting seeding process for {classes.count()} classes...")

for cls in classes:
    students_to_create = []
    print(f"Generating 5 students for class {cls.class_id} ({cls.class_name})...")
    
    for i in range(1, 6):
        seq = f"{i:02d}"
        s_id = f"{cls.class_id}{seq}"
        
        # We use get_or_create to avoid duplicates if re-run
        students_to_create.append(Student(
            student_id=s_id,
            name=generate_name(),
            class_obj=cls,
            password="123456",
            # Giving them a random budget so they don't start at zero for visualization
            monthly_budget=round(random.uniform(1000, 3000), 2)
        ))
    
    # Bulk create for efficiency
    Student.objects.bulk_create(students_to_create, ignore_conflicts=True)
    total_created += 5

print(f"\nFinalized seeding. Attempted to create {total_created} student records.")
