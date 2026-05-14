from django.db import models

# ==========================================
# 1. 用户权限类（基础信息）
# ==========================================

class Admin(models.Model):
    """管理员表"""
    username = models.CharField(max_length=100, unique=True, verbose_name="用户名")
    password = models.CharField(max_length=128, verbose_name="密码")

    class Meta:
        db_table = 'admin'
        verbose_name = "管理员"
        verbose_name_plural = "管理员"

class Class(models.Model):
    """班级表"""
    class_id = models.CharField(max_length=50, primary_key=True, verbose_name="班级ID")
    department = models.CharField(max_length=100, verbose_name="所属院系")
    class_name = models.CharField(max_length=100, verbose_name="班级名称")
    grade = models.CharField(max_length=50, verbose_name="年级")

    class Meta:
        db_table = 'classes'
        verbose_name = "班级"
        verbose_name_plural = "班级"

class Student(models.Model):
    """学生表"""
    student_id = models.CharField(max_length=50, primary_key=True, verbose_name="学号")
    name = models.CharField(max_length=50, verbose_name="学生姓名")
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, db_column='class_id', related_name='students', verbose_name="所属班级")
    password = models.CharField(max_length=128, default="123456", verbose_name="登录密码")
    monthly_budget = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="每月生活费/预算")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="入学时间/创建时间")

    class Meta:
        db_table = 'students'
        verbose_name = "学生"
        verbose_name_plural = "学生"

class Teacher(models.Model):
    """教师表"""
    teacher_id = models.CharField(max_length=50, primary_key=True, verbose_name="教师工号")
    name = models.CharField(max_length=50, verbose_name="姓名")
    password = models.CharField(max_length=128, default="123456", verbose_name="登录密码")
    contact = models.CharField(max_length=50, blank=True, null=True, verbose_name="联系方式")

    class Meta:
        db_table = 'teachers'
        verbose_name = "教师"
        verbose_name_plural = "教师"

class TeacherClass(models.Model):
    """教师班级关联表"""
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, db_column='teacher_id', related_name='managed_classes', verbose_name="教师")
    class_obj = models.ForeignKey(Class, on_delete=models.CASCADE, db_column='class_id', related_name='teachers', verbose_name="班级")

    class Meta:
        db_table = 'teacher_classes'
        verbose_name = "教师班级关联"
        verbose_name_plural = "教师班级关联"

# ==========================================
# 2. 业务数据类（原始流水与处理）
# ==========================================

class Transaction(models.Model):
    """消费流水表"""
    transaction_id = models.CharField(max_length=100, primary_key=True, verbose_name="流水号")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, db_column='student_id', related_name='transactions', verbose_name="学生")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="消费金额")
    time = models.DateTimeField(verbose_name="消费时间")
    location = models.CharField(max_length=200, verbose_name="消费地点")
    consume_type = models.CharField(max_length=50, verbose_name="消费类型")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="数据入库时间")

    class Meta:
        db_table = 'transactions'
        verbose_name = "交易流水"
        verbose_name_plural = "交易流水"

class LocationTypeMapping(models.Model):
    """消费类型映射表"""
    keyword = models.CharField(max_length=100, verbose_name="关键词")
    type_name = models.CharField(max_length=50, verbose_name="对应类型")

    class Meta:
        db_table = 'location_type_mapping'
        verbose_name = "消费地点映射"
        verbose_name_plural = "消费地点映射"

class DailyConsumption(models.Model):
    """每日消费汇总表"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, db_column='student_id', related_name='daily_stats', verbose_name="学生")
    date = models.DateField(verbose_name="消费日期")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="当天消费总额")
    avg_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="平均单笔金额")
    transaction_count = models.IntegerField(verbose_name="当天消费频次")

    class Meta:
        db_table = 'daily_consumption'
        verbose_name = "每日消费概览"
        verbose_name_plural = "每日消费概览"

# ==========================================
# 3. 算法结果类（画像与预警）
# ==========================================

class StudentProfile(models.Model):
    """学生画像表"""
    student = models.OneToOneField(Student, on_delete=models.CASCADE, db_column='student_id', primary_key=True, related_name='cluster_profile', verbose_name="学生")
    cluster_id = models.IntegerField(verbose_name="聚类编号")
    profile_name = models.CharField(max_length=50, verbose_name="画像名称")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="最后更新时间")

    class Meta:
        db_table = 'student_profiles'
        verbose_name = "学生画像"
        verbose_name_plural = "学生画像"

class BudgetPrediction(models.Model):
    """预测结果表"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, db_column='student_id', related_name='predictions', verbose_name="学生")
    prediction_date = models.DateField(verbose_name="预测日期")
    predicted_balance = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="预测月底余额")
    alert_status = models.CharField(max_length=20, verbose_name="预警状态")
    calculated_at = models.DateTimeField(auto_now_add=True, verbose_name="计算时间")

    class Meta:
        db_table = 'budget_predictions'
        verbose_name = "预算预测"
        verbose_name_plural = "预算预测"

class AnomalyAlert(models.Model):
    """异常预警记录表"""
    alert_id = models.CharField(max_length=100, primary_key=True, verbose_name="预警ID")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, db_column='student_id', related_name='anomaly_alerts', verbose_name="学生")
    semester = models.CharField(max_length=50, verbose_name="学期标识")
    alert_type = models.CharField(max_length=50, verbose_name="预警类型")
    anomaly_score = models.FloatField(null=True, blank=True, verbose_name="异常分数")
    is_processed = models.IntegerField(default=0, verbose_name="是否已处理")

    class Meta:
        db_table = 'anomaly_alerts'
        verbose_name = "异常预警"
        verbose_name_plural = "异常预警"

# ==========================================
# 4. 交互与配置类（管理功能）
# ==========================================

class Intervention(models.Model):
    """干预记录表"""
    student = models.ForeignKey(Student, on_delete=models.CASCADE, db_column='student_id', related_name='interventions', verbose_name="学生")
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, db_column='teacher_id', related_name='interventions', verbose_name="执行教师")
    alert = models.ForeignKey(AnomalyAlert, on_delete=models.SET_NULL, null=True, db_column='alert_id', related_name='interventions', verbose_name="关联预警")
    intervention_type = models.CharField(max_length=50, verbose_name="措施类型")
    description = models.TextField(verbose_name="详细描述")
    processed_at = models.DateTimeField(auto_now_add=True, verbose_name="处理时间")

    class Meta:
        db_table = 'interventions'
        verbose_name = "帮扶记录"
        verbose_name_plural = "帮扶记录"

class SystemConfig(models.Model):
    """系统配置表"""
    config_key = models.CharField(max_length=100, primary_key=True, verbose_name="配置键")
    config_value = models.CharField(max_length=500, verbose_name="配置值")
    description = models.TextField(blank=True, null=True, verbose_name="描述说明")

    class Meta:
        db_table = 'system_config'
        verbose_name = "系统配置"
        verbose_name_plural = "系统配置"

class SystemLog(models.Model):
    """操作日志表"""
    operator = models.CharField(max_length=100, verbose_name="操作人")
    action = models.CharField(max_length=100, verbose_name="动作")
    details = models.TextField(verbose_name="详情")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="记录时间")

    class Meta:
        db_table = 'system_log'
        verbose_name = "系统日志"
        verbose_name_plural = "系统日志"
