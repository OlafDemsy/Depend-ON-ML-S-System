import os
import django
import random
from datetime import datetime, date, timedelta
from django.db import transaction
from django.db.models import Sum, Count

# Setup Django
import sys
sys.path.append(os.getcwd())
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()

from core.models import Student, Class, Transaction, DailyConsumption, LocationTypeMapping, SystemLog

# 1. 基础映射数据
LOCATIONS = [
    ('一食堂一楼', '餐饮'),
    ('一食堂二楼', '餐饮'),
    ('二食堂', '餐饮'),
    ('清真餐厅', '餐饮'),
    ('校内超市', '购物'),
    ('全家便利店', '购物'),
    ('宿舍洗衣房', '生活服务'),
    ('图书馆复印室', '学习'),
    ('自动贩卖机A', '购物'),
    ('自动贩卖机B', '购物'),
    ('开水房', '生活服务'),
    ('校医院', '医疗'),
]

def seed_data():
    print("--- 开始生成消费流水明细 (近4个月，每天) ---")
    
    # 0. 清理旧数据
    print("0. 正在清理旧的流水与汇总数据...")
    Transaction.objects.all().delete()
    DailyConsumption.objects.all().delete()
    
    students = Student.objects.all()
    if not students.count():
        print("错误: 找不到任何学生数据，请先运行 seed_students.py。")
        return

    today = date.today()
    # 120天即约4个月
    days_to_seed = 120
    start_date = today - timedelta(days=days_to_seed - 1)
    
    total_transactions = 0
    
    # 分配学生画像：每个班级5人，我们按班级分配：1个高消费，1个潜在贫困，3个普通
    # 这样能保证每个班级都有异常样本
    student_list = list(students)
    student_profiles = {}
    
    # 按班级分组分配
    classes = Class.objects.all()
    for cls in classes:
        cls_students = [s for s in student_list if s.class_obj_id == cls.class_id]
        if not cls_students: continue
        # 随机排序一下
        random.shuffle(cls_students)
        # 第一个是高消费
        student_profiles[cls_students[0].student_id] = 'heavy'
        # 第二个是潜在贫困
        if len(cls_students) > 1:
            student_profiles[cls_students[1].student_id] = 'poverty'
        # 剩下的是普通
        for s in cls_students[2:]:
            student_profiles[s.student_id] = 'normal'

    for student in students:
        profile = student_profiles.get(student.student_id, 'normal')
        print(f"正在为学生 {student.name} ({student.student_id}) [画像: {profile}] 生成120天连续数据...")
        
        batch_transactions = []
        batch_daily_summaries = []
        
        for i in range(days_to_seed):
            current_date = start_date + timedelta(days=i)
            
            # 根据画像决定消费行为
            if profile == 'heavy':
                num_tx = random.randint(4, 8)
                min_amt, max_amt = 20, 80
            elif profile == 'poverty':
                num_tx = random.randint(1, 2) # 甚至可能只吃一两顿
                min_amt, max_amt = 3, 10
            else:
                num_tx = random.randint(2, 5)
                min_amt, max_amt = 10, 30
            
            day_total = 0
            day_count = 0
            
            for _ in range(num_tx):
                loc, c_type = random.choice(LOCATIONS)
                amount = round(random.uniform(min_amt, max_amt), 2)
                
                day_total += amount
                day_count += 1
                
                # 随机时间
                tx_time = datetime.combine(current_date, datetime.min.time()) + \
                          timedelta(hours=random.randint(7, 22), minutes=random.randint(0, 59))
                
                tx_id = f"TX{student.student_id}{tx_time.strftime('%y%m%d%H%M%S')}{random.randint(100, 999)}"
                
                batch_transactions.append(Transaction(
                    transaction_id=tx_id,
                    student=student,
                    amount=amount,
                    time=tx_time,
                    location=loc,
                    consume_type=c_type
                ))
            
            if day_count > 0:
                batch_daily_summaries.append(DailyConsumption(
                    student=student,
                    date=current_date,
                    total_amount=day_total,
                    transaction_count=day_count,
                    avg_amount=round(day_total / day_count, 2)
                ))
        
        # 批量写入
        with transaction.atomic():
            Transaction.objects.bulk_create(batch_transactions)
            DailyConsumption.objects.bulk_create(batch_daily_summaries)
        
        total_transactions += len(batch_transactions)
        # print(f"  - 生成 {len(batch_transactions)} 条流水")

    SystemLog.objects.create(
        action="精准数据生成",
        details=f"完成 {students.count()} 名学生连续120天流水生成，总计 {total_transactions} 条记录",
        operator="System"
    )
    print(f"\n--- 生成完毕! 共生成 {total_transactions} 条交易流水记录 ---")

if __name__ == "__main__":
    seed_data()
