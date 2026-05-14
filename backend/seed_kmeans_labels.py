import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()

from core.models import SystemConfig

def seed_extra():
    config, created = SystemConfig.objects.update_or_create(
        config_key='K_MEANS_LABELS',
        defaults={
            'config_value': '',
            'description': '画像标签定义：自定义画像名称，用中英文逗号隔开。如：勤俭之星,普通型,消费达人。若留空则按消费金额升序自动映射。'
        }
    )
    if created:
        print("Created K_MEANS_LABELS config.")
    else:
        print("Updated K_MEANS_LABELS config.")

if __name__ == "__main__":
    seed_extra()
