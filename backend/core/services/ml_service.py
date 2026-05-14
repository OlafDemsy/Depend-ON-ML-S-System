import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from datetime import timedelta
from django.utils import timezone
from django.db.models import Sum, Avg, Count
from ..models import Student, Transaction, DailyConsumption, StudentProfile, BudgetPrediction, AnomalyAlert, SystemConfig, SystemLog
import logging

logger = logging.getLogger(__name__)

class MLService:
    @staticmethod
    def get_config(key, default):
        """动态配置读取与类型转换"""
        try:
            config = SystemConfig.objects.get(config_key=key)
            return type(default)(config.config_value)
        except:
            return default

    @staticmethod
    def run_time_series_prediction():
        """
        时序预测：基于最近 90 天消费明细预测本月总支出。
        数据源：消费明细表 (Transaction) - 严格对齐要求。
        算法：加权滑动平均 (WMA) 趋势预测。
        """
        students = Student.objects.all()
        now = timezone.now()
        import calendar
        _, last_day = calendar.monthrange(now.year, now.month)
        remaining_days = last_day - now.day
        
        predictions_count = 0
        from django.utils.timezone import make_aware
        import datetime
        
        # 计算本月起始时间 (时区安全)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # 【核心修正】只清理自己产生的“预测型”未处理预警，不干扰其他算法
        AnomalyAlert.objects.filter(alert_id__startswith='PRED-', is_processed=0).delete()
        
        predictions_count = 0
        for student in students:
            # 【铁律1】数据窗口：近 90 天 (使用 range query 规避 __date 兼容性问题)
            start_date = now - timedelta(days=90)
            
            # 【铁律2】数据源：消费明细表 (Transaction)
            # 使用 time__gte 替代 time__date__gte，提高数据库兼容性
            qs = Transaction.objects.filter(
                student=student, 
                time__gte=start_date
            ).exclude(consume_type='充值').only('time', 'amount')
            
            if qs.count() < 7: continue 
            
            try:
                # 【核心重构】在 Python 侧进行每日聚合，彻底规避 MySQL 的 __date 兼容性问题
                daily_map = {}
                for t in qs:
                    day_str = t.time.strftime('%Y-%m-%d')
                    daily_map[day_str] = daily_map.get(day_str, 0) + float(t.amount)
                
                # 提取排序后的每日消费序列
                daily_series = [val for key, val in sorted(daily_map.items())]
                
                if len(daily_series) < 3: continue
                
                # 【算法】加权趋势预测
                recent_7 = daily_series[-7:]
                recent_30 = daily_series[-30:]
                
                avg_7 = sum(recent_7) / len(recent_7)
                avg_30 = sum(recent_30) / len(recent_30)
                
                future_daily_avg = max(0, (avg_7 * 0.7) + (avg_30 * 0.3))
                
                # 【核心修正】本月已花总额：使用范围查询替代 time__month
                this_month_spent = Transaction.objects.filter(
                    student=student, 
                    time__gte=month_start
                ).exclude(consume_type='充值').aggregate(Sum('amount'))['amount__sum'] or 0
                
                # 预估全月总支出 = 本月已花 + (预估未来日均 * 本月剩余天数)
                predicted_total_spending = float(this_month_spent) + (future_daily_avg * remaining_days)
                
                # 【回归逻辑】时序预测只负责预估月底支出和判定预算是否紧张
                alert_status = '预警' if predicted_total_spending > float(student.monthly_budget) else '正常'
                
                BudgetPrediction.objects.update_or_create(
                    student=student,
                    prediction_date=now.replace(day=last_day).date(),
                    defaults={
                        'predicted_balance': predicted_total_spending,
                        'alert_status': alert_status,
                        'calculated_at': now
                    }
                )
                predictions_count += 1
            except Exception as e:
                logger.error(f"Prediction failed for {student.student_id}: {str(e)}")
                
        return predictions_count

    @staticmethod
    def run_kmeans_clustering():
        """
        K-Means 画像重构：高性能批量处理版。
        数据源：消费明细表 (Transaction) - 近30天。
        """
        k_value = MLService.get_config('K_MEANS_CLUSTERS', 3)
        now = timezone.now()
        start_30 = now - timedelta(days=30)
        
        # 【性能优化】使用聚合查询一次性获取全校活跃学生的 3D 特征，避免循环查询导致的 N+1 问题
        stats = Transaction.objects.filter(
            time__gte=start_30
        ).exclude(consume_type='充值').values('student_id').annotate(
            total=Sum('amount'),
            count=Count('transaction_id'),
            avg=Avg('amount')
        )
        
        data = list(stats)
        if len(data) < k_value:
            SystemLog.objects.create(action="聚类任务跳过", details=f"活跃样本量({len(data)})不足以支撑 K={k_value}", operator="AI_Engine")
            return 0
        
        try:
            df = pd.DataFrame(data)
            features = df[['total', 'count', 'avg']]
            kmeans = KMeans(n_clusters=k_value, n_init=10, random_state=42)
            df['cluster'] = kmeans.fit_predict(features)
            
            cluster_means = df.groupby('cluster')['total'].mean().sort_values()
            label_map = {}
            
            # 【新特性】动态画像标签
            custom_labels = MLService.get_config('K_MEANS_LABELS', '')
            if custom_labels:
                # 兼容中英文逗号分割，并剔除空格
                labels_template = [l.strip() for l in custom_labels.replace('，', ',').split(',') if l.strip()]
            else:
                # 【优化建议】避免与“高消费”异常预警标签重名，改用画像化描述
                labels_template = ['勤俭型', '普通型', '高支出型', '高频活跃型', '奢侈型']
                
            for i, idx in enumerate(cluster_means.index):
                label_map[idx] = labels_template[i] if i < len(labels_template) else f"类别-{i}"
            
            for _, row in df.iterrows():
                StudentProfile.objects.update_or_create(
                    student_id=row['student_id'],
                    defaults={'cluster_id': int(row['cluster']), 'profile_name': label_map[row['cluster']], 'updated_at': now}
                )
            return len(df)
        except Exception as e:
            SystemLog.objects.create(action="聚类任务崩溃", details=str(e), operator="AI_Engine")
            return 0

    @staticmethod
    def run_isolation_forest_detection():
        """
        孤立森林：异常检测（纵向 + 横向辅助）。
        第一阶段（纵向）：对每个学生的历史消费序列独立建模，发现突发性行为变化。
        第二阶段（横向辅助）：基于全校日均消费分布，发现纵向遗漏的"持续型"异常。
        窗口：近 4 个月 (120天) 的每日汇总数据。
        """
        now = timezone.now()
        # 【铁律1】数据窗口对齐：严格取近 4 个月 (120天)
        start_date = (now - timedelta(days=120)).date()
        
        # 【全量关联管理端参数】
        contamination = MLService.get_config('ISO_CONTAMINATION', 0.05)
        anomaly_threshold = MLService.get_config('DAILY_ANOMALY_THRESHOLD', 2.0)
        voting_threshold = MLService.get_config('IF_VOTING_THRESHOLD', 3)
        social_factor = MLService.get_config('SOCIAL_FILTER_FACTOR', 2.5)
        social_limit = MLService.get_config('SOCIAL_DISMISS_LIMIT', 300.0)
        poverty_threshold = MLService.get_config('POVERTY_MEAN_THRESHOLD', 20.0)
        
        students = Student.objects.all()
        
        # 【核心修正】只清理自己产生的"扫描型"未处理预警（含纵向 IF- 和横向 IF-CS-）
        AnomalyAlert.objects.filter(alert_id__startswith='IF-', is_processed=0).delete()
        
        alerts_count = 0
        # 收集纵向已预警的学生ID，横向阶段跳过这些学生，避免重复预警
        longitudinal_alerted_ids = set()
        
        # 【新增：动态全局基准线】使用全校所有学生近 120 天的中位数
        from django.db.models import Avg as DjAvg
        all_student_avgs = DailyConsumption.objects.filter(
            date__gte=start_date
        ).values('student_id').annotate(
            daily_avg=DjAvg('total_amount')
        )
        if all_student_avgs:
            global_daily_median = np.median([float(x['daily_avg']) for x in all_student_avgs])
        else:
            global_daily_median = 40.0
            
        for s in students:
            # 仅获取最近 4 个月的汇总
            qs = DailyConsumption.objects.filter(student=s, date__gte=start_date).order_by('date')
            count = qs.count()
            # 【铁律2】样本量门槛：至少需要 90 天 (3个月) 的汇总数据才有分析意义
            if count < 90: continue 
            
            try:
                df = pd.DataFrame(list(qs.values('total_amount', 'transaction_count')))
                # 确保全量转为 float 避免与 Decimal 运算冲突
                df['total_amount'] = df['total_amount'].astype(float)
                
                # 【①新增：7天滑动窗口】平滑短期波动噪声
                df['rolling_amount'] = df['total_amount'].rolling(window=7, min_periods=1).mean()
                mean_val = df['rolling_amount'].mean()
                
                iso = IsolationForest(contamination=contamination, random_state=42)
                df['anomaly'] = iso.fit_predict(df[['rolling_amount']])
                
                # 【⑤新增：P95兜底阈值】计算该学生自身消费金额的 95% 分位数
                p95_amount = df['total_amount'].quantile(0.95)
                
                # 【②新增：多窗口投票】统计近14天内有多少个异常窗口
                recent_14_days = df.iloc[-14:]
                anomaly_count = (recent_14_days['anomaly'] == -1).sum()
                
                # 判定逻辑优化
                last_row = df.iloc[-1]
                last_amount = last_row['total_amount']
                alert_type = None
                
                # 【解耦修改】纵向阶段现在只负责捕捉“突发性异常”
                # 如果 14 天内异常频次极高，或者今天触发了紧急阈值
                if anomaly_count >= voting_threshold or (last_row['anomaly'] == -1 and last_amount > mean_val * anomaly_threshold):
                    # 只有当经过社交过滤器校验后，才会被正式标为“异常消费”
                    pass 
                
                # 【核心逻辑】异常消费校准 (社交过滤器)
                if not alert_type:
                    # 仅针对“当前观测点”的突发行为进行判定
                    if last_amount > p95_amount * social_factor and last_amount > 100.0:
                        last_count = last_row['transaction_count']
                        avg_count = df['transaction_count'].mean()
                        
                        # 判定1：高频异常（如短时间内频繁刷卡，疑似盗刷或丢卡）
                        if last_count > 10 or last_count > avg_count * 2:
                            alert_type = '异常消费'
                        # 判定2：低频大额（超出设定的免责限额）
                        elif last_amount > social_limit:
                            alert_type = '异常消费'
                
                # 注意：潜在贫困已移至第二阶段（横向扫描），此处不再重复判定
                
                # 记录预警
                if alert_type:
                    AnomalyAlert.objects.update_or_create(
                        alert_id=f"IF-{now.strftime('%y%m%d')}-{s.student_id}",
                        defaults={
                            'student': s,
                            'semester': f"{now.year}学期",
                            'alert_type': alert_type,
                            'anomaly_score': float(abs(last_amount - mean_val) / (mean_val + 0.1)),
                            'is_processed': 0
                        }
                    )
                    longitudinal_alerted_ids.add(s.student_id)
                    alerts_count += 1
            except Exception as e:
                logger.error(f"IF error for {s.student_id}: {str(e)}")
                continue
        
        # ========== 第二阶段：横向辅助检测 ==========
        # 基于全校学生日均消费分布，发现纵向遗漏的"持续型"异常
        cs_count = MLService._run_cross_sectional_check(
            now, start_date, longitudinal_alerted_ids
        )
        alerts_count += cs_count
        
        return alerts_count

    @staticmethod
    def _run_cross_sectional_check(now, start_date, skip_student_ids):
        """
        横向辅助检测（升级版）：
        不仅看日消费总额，还引入“餐单价”（平均每餐消费）维度。
        """
        cs_threshold = MLService.get_config('CS_ANOMALY_STD_FACTOR', 2.0)
        
        # 1. 聚合全校学生的消费统计：日均总额、总消费额、总消费频次
        from django.db.models import Avg, Sum
        student_stats = DailyConsumption.objects.filter(
            date__gte=start_date
        ).values('student_id').annotate(
            daily_avg=Avg('total_amount'),
            total_sum=Sum('total_amount'),
            count_sum=Sum('transaction_count')
        )
        
        if len(student_stats) < 10:
            return 0
        
        # 2. 构建统计数据
        daily_avgs = []
        meal_avgs = []
        student_data = {}
        
        for row in student_stats:
            d_avg = float(row['daily_avg'])
            # 计算平均餐单价 (total / count)
            m_avg = float(row['total_sum']) / float(row['count_sum']) if row['count_sum'] > 0 else 0
            
            daily_avgs.append(d_avg)
            meal_avgs.append(m_avg)
            student_data[row['student_id']] = {'daily': d_avg, 'meal': m_avg}
        
        # 3. 计算全校基准 (使用中位数 + MAD)
        # 日均总额分布
        global_d_median = np.median(daily_avgs)
        global_d_mad = np.median(np.abs(np.array(daily_avgs) - global_d_median))
        d_std = global_d_mad * 1.4826
        
        # 餐单价分布
        global_m_median = np.median(meal_avgs)
        global_m_mad = np.median(np.abs(np.array(meal_avgs) - global_m_median))
        m_std = global_m_mad * 1.4826
        
        # 判定阈值 (引入管理员配置的 poverty_threshold 作为基准参考)
        poverty_threshold = MLService.get_config('POVERTY_MEAN_THRESHOLD', 20.0)
        d_low_limit = min(global_d_median - cs_threshold * d_std, poverty_threshold)
        m_low_limit = global_m_median - cs_threshold * m_std
        
        cs_alerts = 0
        for sid, data in student_data.items():
            if sid in skip_student_ids:
                continue
            
            # 【双指标判定逻辑】
            alert_type = None
            if data['daily'] < d_low_limit and data['meal'] < m_low_limit:
                alert_type = '潜在贫困'
            # 兜底：如果日均总额极其低（低于管理员设定的基准线），也标记
            elif data['daily'] < poverty_threshold * 0.7:
                alert_type = '潜在贫困'
            
            if alert_type:
                try:
                    student = Student.objects.get(student_id=sid)
                    # 计算综合偏离度作为异常分
                    deviation = (abs(data['daily'] - global_d_median) / (d_std + 0.1) + 
                                abs(data['meal'] - global_m_median) / (m_std + 0.1)) / 2
                    AnomalyAlert.objects.update_or_create(
                        alert_id=f"IF-CS-{now.strftime('%y%m%d')}-{sid}",
                        defaults={
                            'student': student,
                            'semester': f"{now.year}学期",
                            'alert_type': alert_type,
                            'anomaly_score': float(deviation),
                            'is_processed': 0
                        }
                    )
                    cs_alerts += 1
                except Student.DoesNotExist:
                    continue
        
        if cs_alerts > 0:
            logger.info(f"横向扫描完成：发现 {cs_alerts} 名潜在贫困学生 (餐单价基准={global_m_median:.1f}元)")
        
        return cs_alerts

