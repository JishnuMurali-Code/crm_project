import time
import logging

logger = logging.getLogger("crm_app")


class RequestLogMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()

        response = self.get_response(request)

        duration_ms = round((time.time() - start_time) * 1000)

        # ✅ request.user may not exist in some cases (bad middleware order / pre-auth)
        user = getattr(request, "user", None)

        # ✅ only log user id if authenticated
        if user is not None and getattr(user, "is_authenticated", False):
            user_id = getattr(user, "id", None)
        else:
            user_id = None

        logger.info(
            "METHOD=%s PATH=%s STATUS=%s TIME=%sms USER=%s",
            request.method,
            request.path,
            response.status_code,
            duration_ms,
            user_id,
        )

        return response