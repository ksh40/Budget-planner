from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import ThriftItem, ThriftPhoto


@receiver(post_delete, sender=ThriftPhoto)
def delete_photo_file(sender, instance, **kwargs):
    if instance.image:
        try:
            instance.image.delete(save=False)
        except Exception:
            pass


@receiver(post_delete, sender=ThriftItem)
def delete_item_bookmarks(sender, instance, **kwargs):
    from wangapi.models import Bookmark

    Bookmark.objects.filter(kind="thrift.thriftitem", object_id=instance.pk).delete()
