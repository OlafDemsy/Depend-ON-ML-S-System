from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from django_apscheduler.jobstores import DjangoJobStore
from .services.sync_service import SyncService
from .services.ml_service import MLService
from .models import SystemConfig, SystemLog, Transaction
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

def get_config_val(key, default):
    try:
        return SystemConfig.objects.get(config_key=key).config_value
    except:
        return default

def scheduled_daily_task():
    """每日流水同步、汇总与时序预测"""
    logger.info("Scheduler: Starting Daily Tasks...")
    SyncService.sync_daily_transactions()
    SyncService.aggregate_daily_consumption()
    MLService.run_time_series_prediction()
    SystemLog.objects.create(action="自动调度", details="已完成每日流水同步与预测任务", operator="System_Scheduler")

def scheduled_weekly_task():
    """每周异常行为检测"""
    logger.info("Scheduler: Starting Weekly Tasks (Isolation Forest)...")
    MLService.run_isolation_forest_detection()
    SystemLog.objects.create(action="自动调度", details="已完成每周孤立森林检测评估", operator="System_Scheduler")

def scheduled_monthly_task():
    """每月更新画像"""
    logger.info("Scheduler: Starting Monthly Tasks (K-Means)...")
    MLService.run_kmeans_clustering()
    SystemLog.objects.create(action="自动调度", details="已完成每月全校学生画像重构", operator="System_Scheduler")

def chained_daily_task():
    """【对齐计划4】顺序执行：流水同步 -> 汇总 -> 时序预测"""
    logger.info("Scheduler: Starting Daily Chain Tasks (05:00)...")
    try:
        res = SyncService.run_full_chain()
        SystemLog.objects.create(
            action="自动调度(每日)", 
            details=f"完成任务链。同步:{res['sync_msg']}, 汇总:{res['aggregate_count']}, 预测:{res['pred_count']}", 
            operator="System_Scheduler"
        )
    except Exception as e:
        logger.error(f"Daily chain failed: {str(e)}")

def check_startup_sync():
    """【启动补跑】检查昨日数据是否已在库中，若无则自动补跑"""
    yesterday = (timezone.now() - timedelta(days=1)).date()
    # 检查数据库中是否存在昨日的流水
    has_data = Transaction.objects.filter(time__date=yesterday).exists()
    
    if not has_data:
        logger.info(f"Startup: No transaction data found for yesterday ({yesterday}). Executing catch-up...")
        chained_daily_task()
    else:
        logger.info(f"Startup: Transaction data for yesterday ({yesterday}) already exists. Skipping catch-up.")

def start():
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    scheduler.add_jobstore(DjangoJobStore(), "default")

    # 1. 每日链式任务 (固定 05:00 启动)
    daily_hour = get_config_val('SCHEDULE_DAILY_HOUR', '05')
    scheduler.add_job(
        chained_daily_task,
        trigger=CronTrigger(hour=daily_hour, minute=0),
        id="daily_chain_task",
        max_instances=1,
        replace_existing=True,
    )

    # 2. 孤立森林检测 (对齐要求：每年6月与12月1号 06:00 自动执行)
    scheduler.add_job(
        scheduled_weekly_task, # 内部调用 MLService.run_isolation_forest_detection
        trigger=CronTrigger(month='6,12', day=1, hour=6, minute=0),
        id="bi_yearly_anomaly_task",
        max_instances=1,
        replace_existing=True,
    )

    # 3. 每月聚类画像 (每月1号)
    monthly_day = get_config_val('SCHEDULE_MONTHLY_DAY', '1')
    scheduler.add_job(
        scheduled_monthly_task,
        trigger=CronTrigger(day=monthly_day, hour=4, minute=0),
        id="monthly_clustering_task",
        max_instances=1,
        replace_existing=True,
    )

    scheduler.start()
    logger.info("AI 自动化调度引擎已启动 (对齐计划4)...")
    
    # 执行启动补跑检查 (放入线程，避免阻塞 Django 启动主进程)
    import threading
    threading.Thread(target=check_startup_sync, daemon=True).start()
