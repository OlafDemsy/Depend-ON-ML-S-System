import os
import django
import random
from datetime import date

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()

from core.models import Student, DailyConsumption

def seed_april_24_data():
    target_date = date(2026, 4, 24)
    students = Student.objects.all()
    
    if not students.exists():
        print("错误：数据库中没有学生数据，请先导入学生信息。")
        return

    print(f"正在为 {len(students)} 名学生生成 {target_date} 的消费数据...")
    
    created_count = 0
    for s in students:
        # 随机分配消费画像
        rand = random.random()
        
        if rand < 0.05: # 5% 的学生模拟“潜在贫困”
            total_amount = random.uniform(8.0, 14.0)
            transaction_count = random.randint(2, 3)
        elif rand > 0.95: # 5% 的学生模拟“异常突发大额”
            total_amount = random.uniform(150.0, 350.0)
            transaction_count = random.randint(1, 4)
        else: # 90% 的普通学生
            total_amount = random.uniform(25.0, 75.0)
            transaction_count = random.randint(3, 5)
            
        avg_amount = total_amount / transaction_count
        
        # 使用 update_or_create 防止重复运行报错
        DailyConsumption.objects.update_or_create(
            student=s,
            date=target_date,
            defaults={
                'total_amount': round(total_amount, 2),
                'avg_amount': round(avg_amount, 2),
                'transaction_count': transaction_count
            }
        )
        created_count += 1

    print(f"成功生成 {created_count} 条消费数据！日期：{target_date}")

if __name__ == '__main__':
    seed_april_24_data()
