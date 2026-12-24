from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Record


@receiver(post_save, sender=Record)
def on_record_saved(sender, instance, **kwargs):
    """
    Rebuild the FTS search_vector on every save. `update_search_vector` uses
    QuerySet.update, which fires no post_save, so the guard is only for clarity.
    """
    from .services import update_search_vector
    update_search_vector(instance)
