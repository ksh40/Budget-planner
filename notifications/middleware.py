from django.urls import reverse


class TagAdminMessagesMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith(reverse("admin:index")):
            storage = getattr(request, "_messages", None)
            for message in getattr(storage, "_queued_messages", []):
                if "admin" not in (message.extra_tags or ""):
                    message.extra_tags = f"{message.extra_tags or ''} admin".strip()
        return response