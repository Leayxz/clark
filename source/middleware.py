import traceback
from django.http import JsonResponse
from .telemetry.logging import logger


class ExceptionHandlingMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        trace = traceback.extract_tb(exception.__traceback__)[-1]
        print(f"❌ {type(exception).__name__}: {exception} | Arquivo: {trace.filename}:{trace.lineno}:1")
        logger.exception(f"❌ {type(exception).__name__}: {exception} | Arquivo: {trace.filename}:{trace.lineno}:1")
        return JsonResponse(data={}, status=500)
