from recipes.models import ChefProfile
from .featured import is_featured


def posting(request):
    user = request.user
    if not user.is_authenticated:
        return {"can_post": False, "is_featured": False}
    chef = ChefProfile.objects.filter(user=user).first()
    return {"can_post": user.is_staff or bool(chef and chef.is_approved),
            "is_featured": is_featured(user)}