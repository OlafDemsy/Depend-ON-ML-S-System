import os
import django
import sys
import json
# Set up Django environment
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "server.settings")
import django
django.setup()

from rest_framework.test import APIRequestFactory, force_authenticate
from core.views import SystemConfigViewSet
from core.models import Admin

def test_config_get():
    factory = APIRequestFactory()
    view = SystemConfigViewSet.as_view({'get': 'list'})
    
    # Create or get an admin user
    admin, _ = Admin.objects.get_or_create(username='admin', defaults={'password': 'password'})
    
    request = factory.get('/config/')
    # We bypass the decorator by calling the view directly OR we can simulate authentication
    # But since the decorator is on 'dispatch', calling view() will trigger it.
    
    # To bypass decorator for testing the view logic:
    # We can try to call the list method directly if possible, or just mock the request.
    
    try:
        response = view(request)
        print(f"Status Code: {response.status_code}")
        print(f"Response Data: {response.data}")
    except Exception as e:
        print(f"Error caught: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_config_get()
