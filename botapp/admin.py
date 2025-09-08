# /home/user/Work/BotOneCommunity/tgmoderator/botapp/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import BotConfig, BlacklistWord, ModerationLog, ChatMember


@admin.register(BotConfig)
class BotConfigAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'is_active_display',
        'welcome_enabled',
        'require_approval',
        'admin_chat_display',
        'user_chat_display',
        'updated_at'
    )
    list_filter = ('is_active', 'welcome_enabled', 'require_approval', 'created_at')
    search_fields = ('name',)
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        ('Основні налаштування', {
            'fields': ('name', 'is_active')
        }),
        ('Налаштування привітання', {
            'fields': (
                'welcome_enabled',
                'greeting_template',
                'rules',
                'instruction',
                'delete_welcome_after_minutes',
                'pin_welcome_message'
            ),
            'classes': ['collapse']
        }),
        ('Налаштування модерації', {
            'fields': (
                'require_approval',
                'restrict_new_members',
                'restriction_time_minutes'
            ),
            'classes': ['collapse']
        }),
        ('Чати', {
            'fields': ('admin_chat_id', 'user_chat_id'),
            'classes': ['collapse']
        }),
        ('Метадані', {
            'fields': ('created_at', 'updated_at'),
            'classes': ['collapse']
        }),
    )

    def is_active_display(self, obj):
        if obj.is_active:
            return format_html(
                '<span style="color: green; font-weight: bold;">🟢 Активна</span>'
            )
        return format_html(
            '<span style="color: red;">🔴 Неактивна</span>'
        )

    is_active_display.short_description = 'Статус'

    def user_chat_display(self, obj):
        if obj.user_chat_id:
            return format_html(
                '<code>{}</code>',
                obj.user_chat_id
            )
        return '❌ Не встановлено'

    user_chat_display.short_description = 'Користувацький чат'

    def admin_chat_display(self, obj):
        if obj.admin_chat_id:
            return format_html('<code>{}</code>', obj.admin_chat_id)
        return '❌ Не встановлено'

    admin_chat_display.short_description = 'Адмін чат'

@admin.register(BlacklistWord)
class BlacklistWordAdmin(admin.ModelAdmin):
    list_display = ('word', 'created_at')
    search_fields = ('word',)
    readonly_fields = ('created_at',)


@admin.register(ChatMember)
class ChatMemberAdmin(admin.ModelAdmin):
    list_display = ('username', 'chat_id', 'is_admin_display', 'joined_at')
    search_fields = ('username',)
    list_filter = ('status', 'joined_at')  # замість is_admin
    readonly_fields = ('joined_at',)

    def is_admin_display(self, obj):
        # Вважаємо адміністратором, якщо статус creator або administrator
        return obj.status in ['creator', 'administrator']
    is_admin_display.boolean = True
    is_admin_display.short_description = 'Адмін'



@admin.register(ModerationLog)
class ModerationLogAdmin(admin.ModelAdmin):
    list_display = ('chat_member_display', 'action', 'reason', 'created_at')
    search_fields = ('username', 'reason')
    list_filter = ('action', 'created_at')
    readonly_fields = ('created_at',)

    def chat_member_display(self, obj):
        return obj.username or f"ID:{obj.user_id}"
    chat_member_display.short_description = 'Учасник'
