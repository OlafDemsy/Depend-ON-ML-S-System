from rest_framework import serializers
from .models import (
    Admin, Class, Student, Teacher, TeacherClass, 
    Transaction, LocationTypeMapping, DailyConsumption,
    StudentProfile, BudgetPrediction, AnomalyAlert, 
    Intervention, SystemConfig, SystemLog
)

class AdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Admin
        fields = ['id', 'username']

class ClassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Class
        fields = '__all__'

class TeacherSerializer(serializers.ModelSerializer):
    managed_classes = serializers.SerializerMethodField()

    class Meta:
        model = Teacher
        fields = ['teacher_id', 'name', 'contact', 'managed_classes']
    
    def get_managed_classes(self, obj):
        # 返回该老师所管辖的班级详细信息 (用于前端显示)
        return [{"class_id": tc.class_obj.class_id, "class_name": tc.class_obj.class_name} 
                for tc in obj.managed_classes.all()]

class StudentAdminSerializer(serializers.ModelSerializer):
    """教师/管理员查看学生时使用的序列化器"""
    class_name = serializers.CharField(source='class_obj.class_name', read_only=True)
    predicted_expenditure = serializers.SerializerMethodField()
    portrait = serializers.SerializerMethodField()
    
    class Meta:
        model = Student
        fields = ['student_id', 'name', 'class_obj', 'class_name', 'monthly_budget', 'predicted_expenditure', 'portrait', 'created_at']

    def get_predicted_expenditure(self, obj):
        # 尝试从时序预测表获取最新一条预测记录
        pred = BudgetPrediction.objects.filter(student=obj).order_by('-calculated_at').first()
        return float(pred.predicted_balance) if pred else None

    def get_portrait(self, obj):
        # 1. 获取长期消费画像 (K-Means 聚类结果)
        profile = StudentProfile.objects.filter(student=obj).first()
        base_label = profile.profile_name if profile else None

        # 2. 获取实时突发异常 (孤立森林结果)
        alert = AnomalyAlert.objects.filter(
            student=obj, 
            is_processed=0
        ).order_by('-alert_id').first()
        
        # 3. 融合逻辑：如果存在突发异常，且异常类型与长期画像不一致，则标记为异常
        if alert:
            return alert.alert_type # 优先展示“待处理”的突发警报
            
        return base_label

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'

class DailyConsumptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = DailyConsumption
        fields = '__all__'

class AnomalyAlertSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.name', read_only=True)
    class_name = serializers.CharField(source='student.class_obj.class_name', read_only=True)

    class Meta:
        model = AnomalyAlert
        fields = '__all__'

class SystemConfigSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source='config_key', read_only=True)
    key = serializers.CharField(source='config_key', read_only=True)
    value = serializers.CharField(source='config_value')

    class Meta:
        model = SystemConfig
        fields = ['id', 'key', 'value', 'description']

class SystemLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemLog
        fields = '__all__'

class InterventionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Intervention
        fields = '__all__'
