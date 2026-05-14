import os
import django
import sys

# 设置环境
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

from core.models import SystemConfig

def seed_configs():
    configs = [
        # AI 模型核心参数
        {
            "config_key": "KMEANS_CLUSTERS",
            "config_value": "3",
            "description": "K-Means 聚类簇数：定义学生画像的分类粒度（建议 3-5 之间）。"
        },
        {
            "config_key": "ISO_FOREST_CONTAMINATION",
            "config_value": "0.05",
            "description": "孤立森林异常比例：定义异常消费检测的灵敏度（0.01-0.1 之间，越小越严格）。"
        },
        {
            "config_key": "DAILY_SPIKE_THRESHOLD",
            "config_value": "2.0",
            "description": "日消费突发阈值：单日消费超过近30日均值的倍数时触发预警。"
        },
        # 自动化任务时间表 (24小时制)
        {
            "config_key": "SCHEDULE_DAILY_HOUR",
            "config_value": "02",
            "description": "每日预测执行时间：系统将在每日此时执行流水同步、汇总与时序预测。"
        },
        {
            "config_key": "SCHEDULE_WEEKLY_DAY",
            "config_value": "0",
            "description": "异常检测执行周期：0代表周一，系统将在每周此时运行孤立森林全局检测。"
        },
        {
            "config_key": "SCHEDULE_MONTHLY_DAY",
            "config_value": "1",
            "description": "聚类画像更新日期：每月几号重新生成全校学生画像标签。"
        }
    ]

    print("正在初始化 AI 模型配置项...")
    for cfg in configs:
        obj, created = SystemConfig.objects.update_or_create(
            config_key=cfg["config_key"],
            defaults={
                "config_value": cfg["config_value"],
                "description": cfg["description"]
            }
        )
        status = "新增" if created else "更新"
        print(f"  [{status}] {cfg['config_key']} -> {cfg['config_value']}")

    print("\n配置初始化成功！请进入管理员后台查看。")

if __name__ == "__main__":
    seed_configs()
