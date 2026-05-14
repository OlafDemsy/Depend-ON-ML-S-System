import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
django.setup()

import jwt
from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken
from core.models import Admin

admin = Admin.objects.first()
print(f"Testing for admin: {admin.username}")

refresh = RefreshToken.for_user(admin)
refresh['user_id'] = admin.id

access_token = str(refresh.access_token)
print("Access token generated.")

try:
    payload = jwt.decode(access_token, settings.SECRET_KEY, algorithms=['HS256'])
    print("Success! Payload:", payload)
except Exception as e:
    print("Decode Failed! Exception:", repr(e))
