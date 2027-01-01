from datetime import timedelta
from django.utils import timezone


def is_featured(user):
    from .models import PaymentRequest
    return user.is_authenticated and PaymentRequest.objects.filter(
        user=user, plan="featured", approved=True,
        created_at__gte=timezone.now() - timedelta(days=30)).exists()