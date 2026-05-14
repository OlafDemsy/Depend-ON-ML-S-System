from django.core.management.base import BaseCommand
from ...services.sync_service import SyncService
from ...services.ml_service import MLService
from django.utils import timezone

class Command(BaseCommand):
    help = '运行校园消费平台自动化任务 (流水同步、数据汇总、AI 算法)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            choices=['daily', 'monthly', 'yearly', 'all'],
            default='daily',
            help='任务类型: daily(同步+汇总+预测), monthly(聚类画像), yearly(异常检测)'
        )

    def handle(self, *args, **options):
        task_type = options['type']
        self.stdout.write(self.style.SUCCESS(f"开始执行任务: {task_type} - {timezone.now()}"))

        if task_type in ['daily', 'all']:
            self.stdout.write("正在执行每日同步与汇总...")
            success, msg = SyncService.sync_daily_transactions()
            if success:
                self.stdout.write(self.style.SUCCESS(f"流水同步成功: {msg}"))
                counts = SyncService.aggregate_daily_consumption()
                self.stdout.write(self.style.SUCCESS(f"数据聚合完成: {counts} 条记录"))
                
                self.stdout.write("正在执行时序预测...")
                p_count = MLService.run_time_series_prediction()
                self.stdout.write(self.style.SUCCESS(f"预测完成: {p_count} 位学生"))
            else:
                self.stdout.write(self.style.WARNING(f"流水同步跳过: {msg}"))

        if task_type in ['monthly', 'all']:
            self.stdout.write("正在执行 K-Means 聚类画像...")
            c_count = MLService.run_kmeans_clustering()
            self.stdout.write(self.style.SUCCESS(f"画像更新完成: {c_count} 位学生"))

        if task_type in ['yearly', 'all']:
            self.stdout.write("正在执行孤立森林异常检测...")
            a_count = MLService.run_isolation_forest_detection()
            self.stdout.write(self.style.SUCCESS(f"异常检测完成: 发现 {a_count} 处潜在异常"))

        self.stdout.write(self.style.SUCCESS("所有任务执行完毕!"))
