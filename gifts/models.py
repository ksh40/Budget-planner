from django.conf import settings
from django.db import models


class GiftBookmark(models.Model):

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="gift_bookmarks",
    )
    product_id = models.CharField(max_length=255, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "product_id"],
                name="unique_gift_bookmark_per_user",
            )
        ]

    def __str__(self):
        return f"{self.user_id} saved {self.product_id}"
