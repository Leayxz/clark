import random
from django.http import JsonResponse
from django.shortcuts import render

from ..container import redis_client
from ..telemetry.metrics import page_views


def onboarding(request):
    page_views.add(1, {"route": "/"})
    return render(request, "onboarding.html")


def social_proof(request):
    ONE_DAY = 86500
    cached = redis_client.get("social_proof:active_automations")
    if cached: return JsonResponse({"active_automations": cached}) 
    redis_client.set("social_proof:active_automations", random.randint(30, 40), ex=ONE_DAY)
    return JsonResponse({"active_automations": cached})
