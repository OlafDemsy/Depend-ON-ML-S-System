import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'server.settings')
django.setup()
from core.services.ml_service import MLService
from core.models import AnomalyAlert

print("Triggering Isolation Forest Detection...")
count = MLService.run_isolation_forest_detection()
print(f"Algorithm finished. Generated {count} new alerts.")

# Print some results
alerts = AnomalyAlert.objects.all().order_by('-alert_id')[:10]
for a in alerts:
    print(f"Student: {a.student.name}, Type: {a.alert_type}, ID: {a.alert_id}")
