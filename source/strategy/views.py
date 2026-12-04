from django.shortcuts import render
from ..authentication.decorators import authenticated


@authenticated
def page_strategy(request):
    return render(request, "strategy.html")
