from django.shortcuts import render

from ..authentication.decorators import authenticated
from ..constants import Automation


@authenticated
def page_payment(request):
    return render(request, "payment.html", {
        "price_full": Automation.FULL_PRICE,
        "price_discounted": Automation.DISCOUNTED_PRICE,
    })
