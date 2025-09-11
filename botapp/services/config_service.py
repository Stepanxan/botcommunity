from asgiref.sync import sync_to_async
from botapp.models import BotConfig

@sync_to_async
def get_active_config():
    return BotConfig.objects.first()