from django.contrib import admin
from .models import BotUser

@admin.register(BotUser)
class BotUserAdmin(admin.ModelAdmin):
    list_display = ("telegram_id", "username", "first_name", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("telegram_id", "username", "first_name", "last_name")
