import os
import django

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()

from core.models import SystemConfig

def seed_new_configs():
    configs = [
        {
            'key': 'IF_VOTING_THRESHOLD',
            'value': '3',
            'desc': '异常投票触发阈值：14天观测窗口内，模型判定异常的天数达到该阈值才正式发送预警。'
        },
        {
            'key': 'SOCIAL_FILTER_FACTOR',
            'value': '2.5',
            'desc': '社交过滤器偏离度：单日消费超过自身历史P95水平的多少倍判定为异常风险。'
        },
        {
            'key': 'SOCIAL_DISMISS_LIMIT',
            'value': '300.0',
            'desc': '社交请客免责限额：单日大额消费低于此值且频次低时，系统视为社交请客而不预警。'
        },
        {
            'key': 'POVERTY_MEAN_THRESHOLD',
            'value': '20.0',
            'desc': '贫困帮扶日均基准：学生近120天日均消费低于此数值时判定为潜在贫困。'
        }
    ]

    for c in configs:
        obj, created = SystemConfig.objects.update_or_create(
            config_key=c['key'],
            defaults={
                'config_value': c['value'],
                'description': c['desc']
            }
        )
        if created:
            print(f"Created config: {c['key']}")
        else:
            print(f"Updated config: {c['key']}")

if __name__ == '__main__':
    seed_new_configs()
