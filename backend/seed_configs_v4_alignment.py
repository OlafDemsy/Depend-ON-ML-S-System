import os
import django
import sys

# 设置环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

from core.models import SystemConfig

def seed_alignment_v4():
    configs = [
        # 更新每日执行时间为 05:00
        {
            "config_key": "SCHEDULE_DAILY_HOUR",
            "config_value": "05",
            "description": "每日任务链执行时间：凌晨 05:00 执行流水同步 (Sync) -> 汇总 (Aggregate) -> 预测 (Predict)。"
        },
        # 更新孤立森林描述（实际代码已改为半年制）
        {
            "config_key": "SCHEDULE_WEEKLY_DAY",
            "config_key_new": "SCHEDULE_SEMI_ANNUAL", # 虽然键没变，但描述要更新
            "config_value": "6,12", 
            "description": "异常检测执行频率：每年 6 月与 12 月的 1 号执行，分析 4-6 个月数据窗口。"
        }
    ]

    print("正在对齐计划4：更新调度配置参数...")
    
    # 特殊处理：将原来的 SCHEDULE_WEEKLY_DAY 逻辑上的键更新映射（如果需要）
    # 这里保持键名一致，但更新含义
    SystemConfig.objects.update_or_create(
        config_key="SCHEDULE_DAILY_HOUR",
        defaults={
            "config_value": "05",
            "description": "每日任务链执行时间：凌晨 05:00 顺序执行：流水同步 -> 消费汇总 -> 时序预测。"
        }
    )
    
    SystemConfig.objects.update_or_create(
        config_key="SCHEDULE_WEEKLY_DAY",
        defaults={
            "config_value": "6,12",
            "description": "孤立森林检测频率：每年 6 月与 12 月的 1 号执行（半年检），覆盖 4-6 个月数据窗口。"
        }
    )

    print("对齐配置更新成功！")

if __name__ == "__main__":
    seed_alignment_v4()
