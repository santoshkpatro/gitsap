from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.urls import reverse
from django.utils import timezone

from gitsap.services.user_avatar_service import UserAvatarService
from gitsap.models.base import BaseUUIDTimestampModel


class UserManager(BaseUserManager):
    def create_superuser(self, username, primary_email, full_name, password):
        user = self.model(
            username=username,
            primary_email=self.normalize_email(primary_email),
            full_name=full_name,
        )
        user.set_password(password)
        user.activated_at = timezone.now()
        user.is_superuser = True
        user.save(using=self._db)
        return user


class User(BaseUUIDTimestampModel, AbstractBaseUser):
    username = models.CharField(max_length=128)
    full_name = models.CharField(max_length=128, blank=True, null=True)
    primary_email = models.EmailField(max_length=128, blank=True, null=True)
    is_superuser = models.BooleanField(default=False)
    password_reset_required = models.BooleanField(default=False)
    activated_at = models.DateTimeField(blank=True, null=True)

    REQUIRED_FIELDS = ["full_name", "primary_email"]
    USERNAME_FIELD = "username"

    objects = UserManager()

    class Meta:
        db_table = "users"
        constraints = [
            models.UniqueConstraint(fields=["username"], name="uq_users_username")
        ]

    def __str__(self):
        return self.primary_email

    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, always
        return True

    def has_module_perms(self, app_label):
        "Does the user have permissions to view the app `app_label`?"
        # Simplest possible answer: Yes, always
        return True

    @property
    def avatar_url(self):
        """
        The user's generated avatar (see UserAvatarService). ?v= changes when
        the drawing does, so browsers don't keep an old cached picture.
        """

        url = reverse("accounts-avatar-view", kwargs={"username": self.username})
        return f"{url}?v={UserAvatarService.VERSION}"

    @property
    def is_staff(self):
        "Is the user a member of staff?"
        # Simplest possible answer: All superusers are staff
        return self.is_superuser
