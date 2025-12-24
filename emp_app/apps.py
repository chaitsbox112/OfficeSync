# apps.py
from django.apps import AppConfig

class EmpAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'emp_app'
    verbose_name = 'Employee Management'