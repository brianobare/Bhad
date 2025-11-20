from django.db import models


class UserProfilePlaceholder(models.Model):
    """Placeholder model to ensure the `users` app is importable.

    In a full implementation this app would define user registration and
    authentication extensions. For now it keeps Django startup stable.
    """
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "users placeholder"
        verbose_name_plural = "users placeholders"
