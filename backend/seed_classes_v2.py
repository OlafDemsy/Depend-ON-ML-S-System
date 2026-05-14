import sys
import os

# Set up Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
import django
django.setup()

from core.models import Class

new_classes = [
    {"class_id": "202401", "class_name": "2024级计算机科学与技术01班", "department": "计算机学院", "grade": "2024"},
    {"class_id": "202402", "class_name": "2024级计算机科学与技术02班", "department": "计算机学院", "grade": "2024"},
    {"class_id": "202403", "class_name": "2024级软件工程01班", "department": "软件学院", "grade": "2024"},
    {"class_id": "202404", "class_name": "2024级人工智能01班", "department": "人工智能学院", "grade": "2024"},
    {"class_id": "202301", "class_name": "2023级计算机科学与技术01班", "department": "计算机学院", "grade": "2023"},
    {"class_id": "202302", "class_name": "2023级物联网工程01班", "department": "信息学院", "grade": "2023"},
    {"class_id": "202303", "class_name": "2023级大数据技术01班", "department": "信息学院", "grade": "2023"},
    {"class_id": "202201", "class_name": "2022级计算机科学与技术01班", "department": "计算机学院", "grade": "2022"},
    {"class_id": "202202", "class_name": "2022级软件工程01班", "department": "软件学院", "grade": "2022"},
    {"class_id": "202203", "class_name": "2022级网络安全01班", "department": "计算机学院", "grade": "2022"},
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
        print(f"Skipped: {data['class_id']}")

print(f"\nSuccessfully seeded {count} standardized classes.")
