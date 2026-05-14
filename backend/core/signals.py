from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Class, Student, Teacher, SystemConfig, SystemLog

@receiver(post_save, sender=Class)
def log_class_save(sender, instance, created, **kwargs):
    action = "创建班级" if created else "更新班级"
    SystemLog.objects.create(
        action=action,
        details=f"操作了班级: {instance.class_name} ({instance.class_id})",
        operator="System" # 信号量中较难直接获取当前 Request User，通常记录为系统自动或在此处由逻辑补充
    )

@receiver(post_delete, sender=Class)
def log_class_delete(sender, instance, **kwargs):
    SystemLog.objects.create(
        action="删除班级",
        details=f"删除了班级: {instance.class_name} ({instance.class_id})",
        operator="System"
    )

@receiver(post_save, sender=Student)
def log_student_save(sender, instance, created, **kwargs):
    if not created: # 管理员只能修改，不在此处处理由老师创建的逻辑（除非后期统一）
        SystemLog.objects.create(
            action="更新学生记录",
            details=f"更新了学生: {instance.name} ({instance.student_id})",
            operator="System"
        )

@receiver(post_delete, sender=Student)
def log_student_delete(sender, instance, **kwargs):
    SystemLog.objects.create(
        action="删除学生",
        details=f"删除了学生: {instance.name} ({instance.student_id})",
        operator="System"
    )

@receiver(post_save, sender=SystemConfig)
def log_config_save(sender, instance, created, **kwargs):
    SystemLog.objects.create(
        action="修改系统配置",
        details=f"调整了配置项: {instance.config_key}",
        operator="System"
    )
