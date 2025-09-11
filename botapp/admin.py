from django.contrib import admin
from .models import BotConfig, ChatMember, ModerationLog, BlacklistWord


@admin.register(BotConfig)
class BotConfigAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'admin_chat_id', 'user_chat_id', 'created_at']
    list_filter = ['is_active', 'welcome_enabled', 'require_approval']
    search_fields = ['name']

    fieldsets = (
        ('Загальні налаштування', {
            'fields': ('name', 'is_active')
        }),
        ('Налаштування чатів', {
            'fields': ('admin_chat_id', 'user_chat_id')
        }),
        ('Шаблон привітання', {
            'fields': ('welcome_enabled', 'greeting_template', 'rules', 'instruction')
        }),
        ('Модерація', {
            'fields': ('require_approval', 'restrict_new_members', 'restriction_time_minutes')
        }),
        ('Додаткові налаштування', {
            'fields': ('delete_welcome_after_minutes', 'pin_welcome_message')
        })
    )


@admin.register(ChatMember)
class ChatMemberAdmin(admin.ModelAdmin):
    list_display = ['user_id', 'display_name', 'status', 'is_approved', 'is_banned', 'joined_at']
    list_filter = ['status', 'is_approved', 'is_banned', 'is_restricted', 'chat_id']
    search_fields = ['username', 'first_name', 'last_name', 'user_id']
    readonly_fields = ['user_id', 'joined_at', 'last_activity']

    def display_name(self, obj):
        return obj.display_name

    display_name.short_description = 'Ім\'я користувача'


@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    list_display = ['user_id', 'user_display_name', 'action', 'admin_username', 'chat_id', 'created_at']
    list_filter = ['action', 'chat_id', 'created_at']
    search_fields = ['username', 'first_name', 'admin_username', 'user_id']
    readonly_fields = ['created_at']
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False  # Заборонити ручне додавання логів


@admin.register(BlacklistWord)
class BlacklistWordAdmin(admin.ModelAdmin):
    list_display = ['word', 'active', 'case_sensitive', 'is_regex', 'created_at']
    list_filter = ['active', 'case_sensitive', 'is_regex']
    search_fields = ['word']
    readonly_fields = ['created_at']