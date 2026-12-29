from django.shortcuts import render

from ..authentication.decorators import authenticated
from ..constants import Automation


@authenticated
def page_affiliate(request):
    return render(request, "affiliate.html", {
        "full_price": Automation.FULL_PRICE_IN_BRL,
        "discounted_price": Automation.DISCOUNTED_PRICE_IN_BRL,
    })


@authenticated
def page_dashboard(request):
    return render(request, "affiliate_dashboard.html")


@authenticated
def page_affiliate_terms(request):
    return render(request, "terms.html")
