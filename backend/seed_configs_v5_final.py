import os
import django
import sys

# 设置环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

from core.models import SystemConfig

def clean_and_seed():
    print("正在清空旧配置并执行 V5 精确对齐初始化 (UTF-8)...")
    
    # 清空旧数据防止乱码残留
    SystemConfig.objects.all().delete()
    
    configs = [
        # AI 核心参数
        {
            "config_key": "KMEANS_CLUSTERS",
            "config_value": "3",
            "description": "K-Means 聚类数：决定学生画像的分类细粒度，推荐范围 3-5。"
        },
        {
            "config_key": "ISO_FOREST_CONTAMINATION",
            "config_value": "0.05",
            "description": "孤立森林灵敏度：数值越小对异常越敏感（建议 0.01-0.1 之间）。"
        },
        {
            "config_key": "DAILY_SPIKE_THRESHOLD",
            "config_value": "2.0",
            "description": "每日异常消费阈值：单日消费超过近30天均值的倍数时触发预警。"
        },
        
        # 自动化调度时间 (对齐计划4)
        {
            "config_key": "SCHEDULE_DAILY_HOUR",
            "config_value": "05",
            "description": "每日任务链执行时间：凌晨 05:00 顺序执行同步、汇总与预测。"
        },
        {
            "config_key": "SCHEDULE_MONTHLY_DAY",
            "config_value": "1",
            "description": "画像重构周期：每月 1 号凌晨执行全校画像重新聚类。"
        },
        {
            "config_key": "SCHEDULE_WEEKLY_DAY",
            "config_value": "6,12",
            "description": "异常审计周期：每年 6 月与 12 月（毕业/寒暑假前夕）执行孤立森林半年检。"
        }
    ]

    for cfg in configs:
        SystemConfig.objects.create(
            config_key=cfg["config_key"],
            config_value=cfg["config_value"],
            description=cfg["description"]
        )

    print("✅ V5 配置初始化成功，数据已清空并按 UTF-8 重载。")

if __name__ == "__main__":
    clean_and_seed()
