import os
import django
import sys

# Setup Django environment
sys.path.append(os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

from core.models import Student, Transaction, DailyConsumption, StudentProfile, BudgetPrediction, AnomalyAlert, Intervention

def clear_all_data():
    print("开始清空数据...")
    
    # 1. 清空算法表
    print("清空算法表...")
    AnomalyAlert.objects.all().delete()
    BudgetPrediction.objects.all().delete()
    StudentProfile.objects.all().delete()
    
    # 2. 清空业务数据表
    print("清空流水和汇总表...")
    Transaction.objects.all().delete()
    DailyConsumption.objects.all().delete()
    
    # 3. 清空干预表（防止外键冲突）
    print("清空干预表...")
    Intervention.objects.all().delete()
    
    # 4. 最后清空学生表
    print("清空学生表...")
    Student.objects.all().delete()
    
    print("所有指定数据已清空。")

if __name__ == "__main__":
    clear_all_data()
