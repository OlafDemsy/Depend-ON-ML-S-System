from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.utils.decorators import method_decorator
from rest_framework import viewsets, permissions, status, views
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    Admin, Class, Student, Teacher, TeacherClass, 
    Transaction, DailyConsumption, AnomalyAlert, 
    SystemConfig, SystemLog, StudentProfile, BudgetPrediction,
    Intervention
)
from .serializers import (
    AdminSerializer, ClassSerializer, StudentAdminSerializer, 
    TeacherSerializer, TransactionSerializer, SystemConfigSerializer,
    SystemLogSerializer, AnomalyAlertSerializer
)
from .decorators import admin_auth_required
from .services.sync_service import SyncService
from .services.ml_service import MLService

# ==========================================
# 权限与认证
# ==========================================

class AdminLoginView(views.APIView):
    """管理员登录接口 (针对自定义 Admin 表)"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        
        try:
            admin = Admin.objects.get(username=username, password=password)
            refresh = RefreshToken.for_user(admin)
            # 注入用户 ID 到 Token
            refresh['user_id'] = admin.id
            
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': AdminSerializer(admin).data
            })
        except Admin.DoesNotExist:
            return Response({'error': '用户名或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)

# ==========================================
# 宏观仪表盘
# ==========================================

@method_decorator(admin_auth_required, name='dispatch')
class AdminDashboardView(views.APIView):
    """管理员主页数据聚合"""
    def get(self, request):
        end_date = timezone.now()
        start_date = end_date - timedelta(days=30)
        
        # 仅统计实际消费汇总
        total_spend = DailyConsumption.objects.filter(
            date__range=[start_date.date(), end_date.date()]
        ).aggregate(Sum('total_amount'))['total_amount__sum'] or 0
        
        daily_stats = DailyConsumption.objects.filter(
            date__range=[start_date.date(), end_date.date()]
        ).values('date').annotate(total=Sum('total_amount')).order_by('date')
        
        # 饼图必须剔除“充值”类型，只看支出
        type_stats = Transaction.objects.filter(
            time__range=[start_date, end_date]
        ).exclude(consume_type='充值').values('consume_type').annotate(value=Sum('amount')).order_by('-value')
        
        # 异常处理统计：老师已处理、未处理、总计
        anomaly_stats = AnomalyAlert.objects.aggregate(
            total=Count('alert_id'),
            processed=Count('alert_id', filter=Q(is_processed=1)),
            unprocessed=Count('alert_id', filter=Q(is_processed=0))
        )
        
        return Response({
            'totalSchoolSpend': float(total_spend),
            'lineChart': list(daily_stats),
            'pieChart': list(type_stats),
            'anomalyAudit': {
                'total': anomaly_stats['total'],
                'processed': anomaly_stats['processed'],
                'unprocessed': anomaly_stats['unprocessed']
            }
        })

@method_decorator(admin_auth_required, name='dispatch')
class ClassViewSet(viewsets.ModelViewSet):
    """班级管理"""
    queryset = Class.objects.all()
    serializer_class = ClassSerializer
    permission_classes = [permissions.AllowAny]

    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        cls = self.get_object()
        start_date = timezone.now().date() - timedelta(days=30)
        
        stats = DailyConsumption.objects.filter(
            student__class_obj=cls,
            date__gte=start_date
        ).aggregate(
            total=Sum('total_amount'),
            avg_daily=Sum('total_amount') / 30
        )
        
        trend = DailyConsumption.objects.filter(
            student__class_obj=cls,
            date__gte=start_date
        ).values('date').annotate(amount=Sum('total_amount')).order_by('date')
        
        return Response({
            'className': cls.class_name,
            'stats': stats,
            'trend': list(trend)
        })

    def perform_destroy(self, instance):
        SystemLog.objects.create(
            action="删除班级",
            details=f"删除了班级: {instance.class_name}",
            operator=self.request.admin_user.username if hasattr(self.request, 'admin_user') else "Admin"
        )
        instance.delete()

@method_decorator(admin_auth_required, name='dispatch')
class TeacherViewSet(viewsets.ModelViewSet):
    """教师管理"""
    queryset = Teacher.objects.all()
    serializer_class = TeacherSerializer
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=['get'], url_path='available-classes')
    def available_classes(self, request):
        teacher_id = request.query_params.get('for_teacher')
        
        # 排除已被“其他”老师管辖的班级
        # 如果提供了 for_teacher，则允许显示该老师自己目前管辖的班级
        query = TeacherClass.objects.all()
        if teacher_id:
            query = query.exclude(teacher_id=teacher_id)
        
        occupied_class_ids = query.values_list('class_obj_id', flat=True)
        available = Class.objects.exclude(class_id__in=occupied_class_ids)
        
        return Response(ClassSerializer(available, many=True).data)

    def perform_create(self, serializer):
        teacher = serializer.save()
        class_ids = self.request.data.get('managed_classes', [])
        for cid in class_ids:
            try:
                cls_obj = Class.objects.get(class_id=cid)
                TeacherClass.objects.create(teacher=teacher, class_obj=cls_obj)
            except Class.DoesNotExist:
                pass
        SystemLog.objects.create(
            action="添加教师",
            details=f"增加了教师: {teacher.name}",
            operator=self.request.admin_user.username if hasattr(self.request, 'admin_user') else "Admin"
        )

    def perform_update(self, serializer):
        teacher = serializer.save()
        class_ids = self.request.data.get('managed_classes', [])
        if class_ids is not None:
            # 安全校验：确保这些班级没有被“其他”老师占用
            conflicts = TeacherClass.objects.filter(class_obj_id__in=class_ids).exclude(teacher=teacher)
            if conflicts.exists():
                from rest_framework.exceptions import ValidationError
                raise ValidationError("选择的班级中已被其他老师管辖")

            # 同步负责班级 (先删除旧的，再添加新的)
            TeacherClass.objects.filter(teacher=teacher).delete()
            for cid in class_ids:
                try:
                    cls_obj = Class.objects.get(class_id=cid)
                    TeacherClass.objects.create(teacher=teacher, class_obj=cls_obj)
                except Class.DoesNotExist:
                    pass
        
        SystemLog.objects.create(
            action="修改教师",
            details=f"修改了教师信息: {teacher.name}",
            operator=self.request.admin_user.username if hasattr(self.request, 'admin_user') else "Admin"
        )

@method_decorator(admin_auth_required, name='dispatch')
class StudentViewSet(viewsets.ModelViewSet):
    """学生管理 (管理员版)"""
    serializer_class = StudentAdminSerializer
    permission_classes = [permissions.AllowAny]
    http_method_names = ['get', 'patch', 'delete']

    def get_queryset(self):
        # 性能加固：预加载班级数据
        return Student.objects.select_related('class_obj').all()

    @action(detail=False, methods=['get'], url_path='grouped')
    def grouped_list(self, request):
        # 性能优化：使用 prefetch_related 一次性拉取所有班级下的学生
        classes = Class.objects.prefetch_related('students').all()
        result = []
        for cls in classes:
            result.append({
                'class_id': cls.class_id,
                'class_name': cls.class_name,
                'department': cls.department,
                'student_count': cls.students.count(),
                'students': StudentAdminSerializer(cls.students.all(), many=True).data
            })
        return Response(result)

@method_decorator(admin_auth_required, name='dispatch')
class TaskTriggerView(views.APIView):
    """手动触发后台自动化任务 (仅限管理员)"""
    def post(self, request):
        task_type = request.data.get('type', 'daily')
        try:
            if task_type == 'daily':
                res = SyncService.run_full_chain()
                msg = f"链式任务执行成功。同步:{res['sync_msg']}, 汇总:{res['aggregate_count']}, 预测:{res['pred_count']}"
            elif task_type == 'monthly':
                MLService.run_kmeans_clustering()
                msg = "K-Means 学生画像更新成功"
            elif task_type == 'yearly':
                MLService.run_isolation_forest_detection()
                msg = "孤立森林异常行为检测成功"
            else:
                return Response({'error': '未知的任务类型'}, status=400)
            
            SystemLog.objects.create(
                action="触发AI任务", 
                details=f"管理员手动触发 {task_type} 任务成功: {msg}", 
                operator=self.request.admin_user.username if hasattr(self.request, 'admin_user') else "Admin"
            )
            return Response({'message': msg})
        except Exception as e:
            return Response({'error': f"任务链故障: {str(e)}"}, status=500)

@method_decorator(admin_auth_required, name='dispatch')
class SystemConfigViewSet(viewsets.ModelViewSet):
    queryset = SystemConfig.objects.all()
    serializer_class = SystemConfigSerializer
    permission_classes = [permissions.AllowAny]

@method_decorator(admin_auth_required, name='dispatch')
class SystemLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SystemLog.objects.all().order_by('-id')
    serializer_class = SystemLogSerializer
    permission_classes = [permissions.AllowAny]

# ==========================================
# 5. 教师端功能模块
# ==========================================

from .decorators import teacher_auth_required

class TeacherLoginView(views.APIView):
    """教师登录接口"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        teacher_id = request.data.get('teacher_id')
        password = request.data.get('password')
        
        try:
            teacher = Teacher.objects.get(teacher_id=teacher_id, password=password)
            teacher.id = teacher.teacher_id  # SimpleJWT compatibility
            refresh = RefreshToken.for_user(teacher)
            refresh['teacher_id'] = teacher.teacher_id
            
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': TeacherSerializer(teacher).data,
                'is_first_login': password == '123456'
            })
        except Teacher.DoesNotExist:
            return Response({'error': '工号或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)

@method_decorator(teacher_auth_required, name='dispatch')
class TeacherChangePasswordView(views.APIView):
    """教师修改密码"""
    def post(self, request):
        new_password = request.data.get('password')
        if not new_password:
            return Response({'error': '新密码不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        
        teacher = request.teacher_user
        teacher.password = new_password
        teacher.save()
        return Response({'message': '密码修改成功'})

@method_decorator(teacher_auth_required, name='dispatch')
class TeacherDashboardView(views.APIView):
    """教师端数据看板 (仅限管辖班级)"""
    def get(self, request):
        teacher = request.teacher_user
        managed_classes = [tc.class_obj for tc in TeacherClass.objects.filter(teacher=teacher)]
        managed_class_ids = [c.class_id for c in managed_classes]
        
        start_date = timezone.now().date() - timedelta(days=30)
        
        class_stats = []
        for cls in managed_classes:
            # 班级消费数据查询集
            class_consumption = DailyConsumption.objects.filter(
                student__class_obj=cls,
                date__gte=start_date
            )
            
            # 班级总消费
            total = class_consumption.aggregate(Sum('total_amount'))['total_amount__sum'] or 0
            
            # 班级月均消费
            avg = float(total) / 30 if total else 0
            
            # 班级每日流水 (用于点开卡片后的详情折线图)
            daily_stats = class_consumption.values('date').annotate(total=Sum('total_amount')).order_by('date')
            
            class_stats.append({
                'class_id': cls.class_id,
                'class_name': cls.class_name,
                'total_spend': float(total),
                'avg_monthly': avg,
                'rolling_stats': list(daily_stats)
            })

        # 全局流水：用于大盘汇总折线图
        global_rolling = DailyConsumption.objects.filter(
            student__class_obj_id__in=managed_class_ids,
            date__gte=start_date
        ).values('date').annotate(total=Sum('total_amount')).order_by('date')
            
        # 4. 待处理预警统计
        pending_alerts_count = AnomalyAlert.objects.filter(
            student__class_obj_id__in=managed_class_ids,
            is_processed=0
        ).count()
            
        return Response({
            'managedClasses': class_stats,
            'rolling_stats': list(global_rolling),
            'summary': {
                'totalManaged': len(managed_classes),
                'pendingAlerts': pending_alerts_count,
                'timestamp': timezone.now()
            }
        })

@method_decorator(teacher_auth_required, name='dispatch')
class TeacherStudentViewSet(viewsets.ModelViewSet):
    """教师端学生管理 (学号自动生成)"""
    serializer_class = StudentAdminSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        # 性能加固：仅限该老师管辖的班级，且预加载班级信息
        managed_class_ids = TeacherClass.objects.filter(teacher=self.request.teacher_user).values_list('class_obj_id', flat=True)
        return Student.objects.filter(class_obj_id__in=managed_class_ids).select_related('class_obj')

    def perform_create(self, serializer):
        # 自动生成学号: Grade + ClassID + Seq (顺延)
        class_obj = Class.objects.get(class_id=self.request.data.get('class_obj'))
        
        # 查找当前该班级学号最大的作为基准进行顺延
        last_student = Student.objects.filter(
            student_id__startswith=class_obj.class_id
        ).order_by('-student_id').first()
        
        if last_student:
            # 假设学号最后两位是序号
            current_seq = int(last_student.student_id[-2:])
            new_seq = f"{current_seq + 1:02d}"
        else:
            new_seq = "01"
            
        new_id = f"{class_obj.class_id}{new_seq}"
        serializer.save(student_id=new_id)
        
        # 记录日志
        SystemLog.objects.create(
            action="添加学生",
            details=f"教师 {self.request.teacher_user.name} 添加了学生: {new_id}",
            operator=f"Teacher:{self.request.teacher_user.teacher_id}"
        )

    @action(detail=True, methods=['get'])
    def details_with_anomaly(self, request, pk=None):
        """学生 30 天消费流水与个人画像详情"""
        student = self.get_object()
        start_date = timezone.now().date() - timedelta(days=30)
        
        # 1. 30天统计 (隐私处理仅限每日总额)
        stats_query = DailyConsumption.objects.filter(
            student=student, 
            date__gte=start_date
        ).values('date').annotate(total=Sum('total_amount')).order_by('date')
        
        total_30 = sum(item['total'] for item in stats_query)
        avg_30 = float(total_30) / 30 if total_30 else 0
        
        # 2. 获取预测数据 (最新一条)
        prediction = BudgetPrediction.objects.filter(student=student).order_by('-calculated_at').first()
        pred_val = float(prediction.predicted_balance) if prediction else None

        # 3. 实时画像逻辑：获取最新的待处理异常
        alert = AnomalyAlert.objects.filter(
            student=student, 
            is_processed=0
        ).order_by('-alert_id').first()
        profile_name = alert.alert_type if alert else "常规状态"

        # 4. 获取当前预警状态 (用于按钮交互)
        anomaly_entry = alert

        # 5. 智能解读 (基于检测类型)
        interpretation = []
        if profile_name == '高消费':
            interpretation.append("【高额消费提醒】近期生活支出显著高于常规水平，请关注资金用途。")
        elif profile_name == '潜在贫困':
            interpretation.append("【异常低消费提醒】近期生活支出严重偏低，请主动沟通以确定是否需要经济资助。")
        elif profile_name == '异常消费':
            interpretation.append("【突发异常提醒】该生平时消费极低，但近期突然出现巨额单笔支出，需警惕卡片盗刷或消费异常。")
        elif profile_name == '消费波动':
            interpretation.append("【消费波动提醒】近期消费节奏出现剧烈起伏，建议关注其生活状态。")
        elif profile_name == '持续低消费':
            interpretation.append("【横向对比提醒】该生长期日均消费显著低于全校平均水平，可能存在经济困难，建议主动关怀。")
        elif profile_name == '持续高消费':
            interpretation.append("【横向对比提醒】该生长期日均消费显著高于全校平均水平，建议了解消费构成是否合理。")
        else:
            interpretation.append("近期消费水平处于正常波动范围内。")

        # 6. 获取历史帮扶记录
        interventions = Intervention.objects.filter(student=student).select_related('teacher', 'alert').order_by('-processed_at')
        intervention_data = [{
            'id': i.id,
            'alert_id': i.alert.alert_id if i.alert else None,
            'teacher_name': i.teacher.name,
            'type': i.intervention_type,
            'alert_type': i.alert.alert_type if i.alert else None,
            'description': i.description,
            'date': i.processed_at.strftime('%Y-%m-%d %H:%M'),
            'handled_summary': f"{i.teacher.name} 于 {i.processed_at.strftime('%Y-%m-%d %H:%M')} 采用「{i.intervention_type}」处理"
        } for i in interventions]

        return Response({
            'stats': list(stats_query),
            'total_30_days': float(total_30),
            'avg_30_days': avg_30,
            'prediction': pred_val,
            'portrait': profile_name,
            'interpretation': interpretation,
            'alert_id': anomaly_entry.alert_id if anomaly_entry else None,
            'interventions': intervention_data
        })

    @action(detail=True, methods=['post'], url_path='handle-alert')
    def handle_alert(self, request, pk=None):
        """标记预警已处理"""
        student = self.get_object()
        alert_id = request.data.get('alert_id')
        try:
            alert = AnomalyAlert.objects.get(alert_id=alert_id, student=student)
            alert.is_processed = 1
            alert.save()
            return Response({'message': '预警处理成功'})
        except AnomalyAlert.DoesNotExist:
            return Response({'error': '未找到对应预警'}, status=404)

    @action(detail=True, methods=['post'], url_path='submit-intervention')
    def submit_intervention(self, request, pk=None):
        """提交帮扶记录并处理预警"""
        student = self.get_object()
        teacher = request.teacher_user
        alert_id = request.data.get('alert_id')
        i_type = request.data.get('intervention_type', '谈话资助')
        desc = request.data.get('description', '')

        try:
            # 1. 查找并更新预警状态
            alert = AnomalyAlert.objects.get(alert_id=alert_id, student=student)
            alert.is_processed = 1
            alert.save()

            # 2. 写入干预记录表
            from .models import Intervention
            Intervention.objects.create(
                student=student,
                teacher=teacher,
                alert=alert,
                intervention_type=i_type,
                description=desc
            )

            # 3. 记录系统日志
            SystemLog.objects.create(
                action="提交帮扶",
                details=f"教师 {teacher.name} 对学生 {student.name} 进行了帮扶: {i_type}",
                operator=f"Teacher:{teacher.teacher_id}"
            )

            return Response({'message': '帮扶记录已提交，预警已关闭'})
        except AnomalyAlert.DoesNotExist:
            return Response({'error': '未找到对应预警'}, status=404)

@method_decorator(teacher_auth_required, name='dispatch')
class TeacherPovertyListView(views.APIView):
    """异常预警中心汇总接口 (返回管辖范围内的所有异常)"""
    def get(self, request):
        teacher = request.teacher_user
        managed_class_ids = TeacherClass.objects.filter(teacher=teacher).values_list('class_obj_id', flat=True)
        
        # 获取所有相关预警 (包含已处理和未处理，不分类别)
        all_alerts = AnomalyAlert.objects.filter(
            student__class_obj_id__in=managed_class_ids
        ).select_related('student', 'student__class_obj').order_by('-alert_id')
        
        # 获取对应的干预记录 (用于获取处理时间)
        intervention_map = {
            i.alert_id: i.processed_at for i in Intervention.objects.filter(alert__in=all_alerts)
        }
        
        result_list = []
        for alert in all_alerts:
            processed_time = None
            if alert.is_processed:
                raw_time = intervention_map.get(alert.alert_id)
                if raw_time:
                    processed_time = raw_time.strftime('%Y-%m-%d %H:%M')
            
            result_list.append({
                'alert_id': alert.alert_id,
                'student_id': alert.student.student_id,
                'student_name': alert.student.name,
                'class_name': alert.student.class_obj.class_name,
                'alert_type': alert.alert_type,
                'is_processed': alert.is_processed,
                'processed_at': processed_time
            })
        
        return Response(result_list)

# ==========================================
# 6. 学生端功能模块
# ==========================================

from .decorators import student_auth_required

class StudentLoginView(views.APIView):
    """学生登录接口"""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        student_id = request.data.get('student_id')
        password = request.data.get('password')
        
        try:
            student = Student.objects.get(student_id=student_id, password=password)
            student.id = student.student_id  # SimpleJWT compatibility
            refresh = RefreshToken.for_user(student)
            refresh['student_id'] = student.student_id
            
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': StudentAdminSerializer(student).data,
                'is_first_login': password == '123456'
            })
        except Student.DoesNotExist:
            return Response({'error': '学号或密码错误'}, status=status.HTTP_401_UNAUTHORIZED)

@method_decorator(student_auth_required, name='dispatch')
class StudentChangePasswordView(views.APIView):
    """学生修改密码"""
    def post(self, request):
        new_password = request.data.get('password')
        if not new_password:
            return Response({'error': '新密码不能为空'}, status=status.HTTP_400_BAD_REQUEST)
        
        student = request.student_user
        student.password = new_password
        student.save()
        return Response({'message': '密码修改成功'})

@method_decorator(student_auth_required, name='dispatch')
class StudentDashboardView(views.APIView):
    """学生个人大盘 (完全基于流水表进行实时统计)"""
    def get(self, request):
        student = request.student_user
        now = timezone.now()
        start_30 = now - timedelta(days=30)
        
        # 1. 深度聚合：仅统计消费记录 (剔除充值)
        all_transactions_30 = Transaction.objects.filter(
            student=student, 
            time__gte=start_30
        ).exclude(consume_type='充值')
        
        # 今日消费
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        today_spend = all_transactions_30.filter(time__gte=today_start).aggregate(Sum('amount'))['amount__sum'] or 0
        
        # 本周消费 (自然周)
        monday_start = today_start - timedelta(days=today_start.weekday())
        week_spend = all_transactions_30.filter(time__gte=monday_start).aggregate(Sum('amount'))['amount__sum'] or 0
        
        # 本月消费
        month_start = today_start.replace(day=1)
        month_spend = all_transactions_30.filter(time__gte=month_start).aggregate(Sum('amount'))['amount__sum'] or 0
        
        # 2. 现金余额 (复用 monthly_budget 字段)
        balance = float(student.monthly_budget)
        
        # 3. 可视化聚合
        # 日均消费
        total_30 = all_transactions_30.aggregate(Sum('amount'))['amount__sum'] or 0
        avg_30 = float(total_30) / 30
        
        # 折线图 (直接使用预先汇总好的 DailyConsumption 表，性能更高且更准确)
        line_chart = DailyConsumption.objects.filter(
            student=student,
            date__gte=start_30.date()
        ).values('date').annotate(total=Sum('total_amount')).order_by('date')
        
        # 饼图 (按类型聚合流水)
        pie_chart = all_transactions_30.values('consume_type').annotate(value=Sum('amount'))
        
        # 4. AI 预测获取 (从计算结果表提取)
        prediction = BudgetPrediction.objects.filter(student=student).order_by('-calculated_at').first()
        
        # 5. 画像获取 (从画像表提取)
        profile = StudentProfile.objects.filter(student=student).order_by('-updated_at').first()

        return Response({
            'balance': balance,
            'stats': {
                'today': float(today_spend),
                'week': float(week_spend),
                'month': float(month_spend),
                'daily_avg': avg_30
            },
            'charts': {
                'line': list(line_chart),
                'pie': list(pie_chart)
            },
            'ai': {
                'predicted_balance': float(prediction.predicted_balance) if prediction else None,
                'alert_status': prediction.alert_status if prediction else "正常",
                'profile_name': profile.profile_name if profile else "分析中..."
            }
        })

@method_decorator(student_auth_required, name='dispatch')
class StudentRechargeView(views.APIView):
    """学生生活费充值接口"""
    def post(self, request):
        amount = request.data.get('amount')
        if not amount or float(amount) <= 0:
            return Response({'error': '金额不合法'}, status=400)
        
        student = request.student_user
        amount_decimal = float(amount)
        
        # 1. 余额累加
        student.monthly_budget = float(student.monthly_budget) + amount_decimal
        student.save()
        
        # 2. 产生一条逻辑上的“充值”流水，方便对账
        Transaction.objects.create(
            transaction_id=f"RECHARGE-{timezone.now().timestamp()}-{student.student_id}",
            student=student,
            amount=amount_decimal, # 这里采用正值代表收入
            time=timezone.now(),
            location="在线充值",
            consume_type="充值"
        )
        
        return Response({'new_balance': student.monthly_budget})

@method_decorator(student_auth_required, name='dispatch')
class StudentProfileView(views.APIView):
    """查看个人画像"""
    def get(self, request):
        profile = StudentProfile.objects.filter(student=request.student_user).first()
        if not profile:
            return Response({'profile_name': '暂无画像', 'cluster_id': -1})
        return Response({
            'profile_name': profile.profile_name,
            'cluster_id': profile.cluster_id,
            'updated_at': profile.updated_at
        })

@method_decorator(student_auth_required, name='dispatch')
class StudentPredictionView(views.APIView):
    """查看月底余额预测"""
    def get(self, request):
        prediction = BudgetPrediction.objects.filter(student=request.student_user).order_by('-calculated_at').first()
        if not prediction:
            return Response({'error': '预测数据生成中'}, status=404)
        return Response({
            'prediction_date': prediction.prediction_date,
            'predicted_balance': float(prediction.predicted_balance),
            'alert_status': prediction.alert_status,
            'calculated_at': prediction.calculated_at
        })

@method_decorator(student_auth_required, name='dispatch')
class StudentTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """学生账单明细中心"""
    serializer_class = TransactionSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        queryset = Transaction.objects.filter(student=self.request.student_user).order_by('-time')
        
        # 过滤器逻辑
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        consume_type = self.request.query_params.get('type')
        
        if start_date:
            queryset = queryset.filter(time__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(time__date__lte=end_date)
        if consume_type:
            queryset = queryset.filter(consume_type=consume_type)
            
        return queryset
