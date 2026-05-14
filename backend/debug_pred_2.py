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

def debug_step_by_step():
    sid = '20220105'
    try:
        student = Student.objects.get(student_id=sid)
        print(f"Student: {student.name} (PK: {student.pk})")
    except Exception as e:
        print(f"Error getting student: {e}")
        return

    all_txs = Transaction.objects.filter(student=student)
    print(f"All transactions count: {all_txs.count()}")
    
    if all_txs.count() > 0:
        first = all_txs.first()
        print(f"First tx: {first.time} | {first.amount} | {first.consume_type}")
        
    # Check current month filter
    now = timezone.now()
    month_txs = Transaction.objects.filter(
        student=student,
        time__year=now.year,
        time__month=now.month
    )
    print(f"Current month txs count: {month_txs.count()}")
    
    # Check 90 day filter
    start_date = (now - timedelta(days=90)).date()
    print(f"Start date: {start_date}")
    
    # Try with raw __gte on time field
    ninty_txs = Transaction.objects.filter(
        student=student,
        time__gte=start_date
    )
    print(f"90d txs count (time__gte): {ninty_txs.count()}")
    
    # Try with time__date__gte
    date_txs = Transaction.objects.filter(
        student=student,
        time__date__gte=start_date
    )
    print(f"90d txs count (time__date__gte): {date_txs.count()}")

if __name__ == "__main__":
    debug_step_by_step()
