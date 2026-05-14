from datetime import timedelta
import datetime
from django.utils import timezone
from django.db.models import Sum, Avg, Count
from ..models import Student, Transaction, DailyConsumption, SystemLog
import random

def get_external_transactions_simulated(date):
    """模拟一卡通流水源，对接用户要求的‘贴合实际’与‘跨度明显’逻辑"""
    students = Student.objects.all()
    mock_data = []
    
    LOCATIONS = [
        ('一食堂一楼', '餐饮'), ('一食堂二楼', '餐饮'), ('二食堂', '餐饮'),
        ('清真餐厅', '餐饮'), ('校内超市', '购物'), ('全家便利店', '购物'),
        ('宿舍洗衣房', '生活服务'), ('图书馆复印室', '学习'),
        ('自动贩卖机A', '购物'), ('自动贩卖机B', '购物'),
        ('开水房', '生活服务'), ('校医院', '医疗'),
    ]

    for student in students:
        # 基于学号末尾固定一个消费画像，保证该生在模拟API同步时行为具有连续性
        last_digit = int(student.student_id[-1])
        if last_digit == 5: # 尾号为5的学生模拟为高消费 (20%)
            profile = 'heavy'
            num_tx = random.randint(4, 8)
            min_amt, max_amt = 20, 80
        elif last_digit == 2: # 尾号为2的学生模拟为潜在贫困 (20%)
            profile = 'poverty'
            num_tx = random.randint(1, 2)
            min_amt, max_amt = 3, 10
        else: # 其余为普通 (60%)
            profile = 'normal'
            num_tx = random.randint(2, 5)
            min_amt, max_amt = 10, 30
            
        for i in range(num_tx):
            loc, c_type = random.choice(LOCATIONS)
            amount = round(random.uniform(min_amt, max_amt), 2)
            
            # 随机时间
            tx_time = timezone.make_aware(timezone.datetime.combine(date, timezone.datetime.min.time()) + \
                      timedelta(hours=random.randint(7, 22), minutes=random.randint(0, 59)))
            
            mock_data.append({
                'transaction_id': f"API-{date.strftime('%Y%m%d')}-{student.student_id}-{i}",
                'student': student,
                'amount': amount,
                'time': tx_time,
                'location': loc,
                'consume_type': c_type
            })
    return mock_data

class SyncService:
    @staticmethod
    def sync_daily_transactions(target_date=None):
        """同步流水 - 移除不稳定的 __date 查询"""
        now = timezone.now()
        if target_date is None:
            target_date = (now - timedelta(days=1)).date()
            
        # 使用范围查询替代 time__date
        day_start = timezone.make_aware(datetime.datetime.combine(target_date, datetime.time.min))
        day_end = timezone.make_aware(datetime.datetime.combine(target_date, datetime.time.max))
        
        if Transaction.objects.filter(time__gte=day_start, time__lte=day_end).exists():
            return False, f"{target_date} 数据已存在"
            
        raw_data = get_external_transactions_simulated(target_date)
        transactions_to_create = []
        for item in raw_data:
            transactions_to_create.append(Transaction(**item))
            
        Transaction.objects.bulk_create(transactions_to_create, ignore_conflicts=True)
        return True, len(transactions_to_create)

    @staticmethod
    def run_full_chain(target_date=None):
        """执行全链式任务：同步 -> 汇总 -> 预测"""
        # 1. 同步
        success, sync_msg = SyncService.sync_daily_transactions(target_date)
        
        # 2. 汇总
        aggregate_count = SyncService.aggregate_daily_consumption(target_date)
        
        # 3. 预测
        from .ml_service import MLService
        pred_count = MLService.run_time_series_prediction()
        
        return {
            'success': success,
            'sync_msg': sync_msg,
            'aggregate_count': aggregate_count,
            'pred_count': pred_count
        }

    @staticmethod
    def aggregate_daily_consumption(target_date=None):
        """汇总每日消费数据 - 移除不稳定的 __date 查询"""
        now = timezone.now()
        if target_date is None:
            target_date = (now - timedelta(days=1)).date()
            
        # 使用范围查询
        day_start = timezone.make_aware(datetime.datetime.combine(target_date, datetime.time.min))
        day_end = timezone.make_aware(datetime.datetime.combine(target_date, datetime.time.max))
        
        DailyConsumption.objects.filter(date=target_date).delete()
        
        # 精确聚合逻辑
        stats = Transaction.objects.filter(
            time__gte=day_start, 
            time__lte=day_end
        ).exclude(consume_type='充值').values('student').annotate(
            total_sum=Sum('amount'),
            avg_val=Avg('amount'),
            t_count=Count('transaction_id')
        )
        
        objs = []
        for item in stats:
            objs.append(DailyConsumption(
                student_id=item['student'],
                date=target_date,
                total_amount=item['total_sum'],
                avg_amount=item['avg_val'],
                transaction_count=item['t_count']
            ))
        
        DailyConsumption.objects.bulk_create(objs)
        return len(objs)
