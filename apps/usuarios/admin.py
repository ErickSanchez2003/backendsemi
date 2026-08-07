from django.contrib import admin
from .models import LoginLog


@admin.register(LoginLog)
class LoginLogAdmin(admin.ModelAdmin):
    list_display  = ['email', 'exitoso', 'rol', 'ip', 'timestamp']
    list_filter   = ['exitoso', 'rol']
    search_fields = ['email', 'ip']
    readonly_fields = ['email', 'exitoso', 'ip', 'user_agent', 'timestamp', 'rol']
    ordering = ['-timestamp']