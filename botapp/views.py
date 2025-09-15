# botapp/views.py
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from telegram import Update
from .bot import application

@csrf_exempt
def telegram_webhook(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body.decode("utf-8"))
            update = Update.de_json(data, application.bot)
            application.update_queue.put_nowait(update)
        except Exception as e:
            print("Webhook error:", e)
        return JsonResponse({"ok": True})
    else:
        return JsonResponse({"ok": False, "error": "Only POST allowed"}, status=405)
