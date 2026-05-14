import os
import django
import sys
from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum

# Setup Django environment
sys.path.append(os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

from core.models import Student, Transaction, BudgetPrediction
from core.services.ml_service import MLService

def debug_prediction(student_id):
    student = Student.objects.get(student_id=student_id)
    now = timezone.now()
    start_date = (now - timedelta(days=90)).date()
    
    print(f"--- Debugging Student {student_id} ---")
    print(f"Now: {now}")
    
    # 1. Check Transactions
    txs = Transaction.objects.filter(
        student=student, 
        time__date__gte=start_date
    ).exclude(consume_type='充值')
    print(f"Total Transactions in 90d: {txs.count()}")
    
    daily_stats = txs.values('time__date').annotate(day_total=Sum('amount')).order_by('time__date')
    print(f"Daily groups: {daily_stats.count()}")
    
    for day in list(daily_stats)[-5:]:
        print(f"  {day['time__date']}: {day['day_total']}")
        
    # 2. Check current month
    this_month_spent = Transaction.objects.filter(
        student=student, 
        time__year=now.year, 
        time__month=now.month
    ).exclude(consume_type='充值').aggregate(Sum('amount'))['amount__sum'] or 0
    print(f"This month spent: {this_month_spent}")
    
    # 3. Run prediction logic
    pred_count = MLService.run_time_series_prediction()
    print(f"Total predictions updated: {pred_count}")
    
    # 4. Check resulting record
    pred = BudgetPrediction.objects.filter(student=student).order_by('-calculated_at').first()
    if pred:
        print(f"Resulting predicted_balance: {pred.predicted_balance}")
        print(f"Calculated at: {pred.calculated_at}")
    else:
        print("No prediction record found!")

if __name__ == "__main__":
    debug_prediction('20220105')
