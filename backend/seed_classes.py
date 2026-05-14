import sys
import os

# Set up Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
import django
django.setup()

from core.models import Class

new_classes = [
    {"class_id": "CS02", "class_name": "计科2202班", "department": "计算机学院", "grade": "2022"},
    {"class_id": "SE01", "class_name": "软工2301班", "department": "软件学院", "grade": "2023"},
    {"class_id": "SE02", "class_name": "软工2302班", "department": "软件学院", "grade": "2023"},
    {"class_id": "AI01", "class_name": "人工智能2401班", "department": "人工智能学院", "grade": "2024"},
    {"class_id": "BD01", "class_name": "大数据2301班", "department": "信息学院", "grade": "2023"},
    {"class_id": "IOT01", "class_name": "物联网2201班", "department": "信息学院", "grade": "2022"},
    {"class_id": "CYBER01", "class_name": "网安2401班", "department": "计算机学院", "grade": "2024"},
    {"class_id": "MATH01", "class_name": "数应2301班", "department": "理学院", "grade": "2023"},
    {"class_id": "ENG01", "class_name": "外英2401班", "department": "外国语学院", "grade": "2024"},
    {"class_id": "ART01", "class_name": "视觉2401班", "department": "艺术学院", "grade": "2024"},
]

count = 0
for data in new_classes:
    obj, created = Class.objects.get_or_create(
        class_id=data["class_id"],
        defaults={
            "class_name": data["class_name"],
            "department": data["department"],
            "grade": data["grade"]
        }
    )
    if created:
        print(f"Created: {data['class_name']} ({data['class_id']})")
        count += 1
    else:
        print(f"Skipped (Already exists): {data['class_id']}")

print(f"\nSuccessfully seeded {count} classes.")
