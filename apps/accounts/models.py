
from django.conf import settings
from django.utils import timezone
from django.db import models

from apps.storage_fields import UserUploadsFileField


class UserProfile(models.Model):
    class Gender(models.TextChoices):
        FEMALE = "female", "女性"
        MALE = "male", "男性"
        NON_BINARY = "non_binary", "非二元／其他"
        PREFER_NOT_TO_SAY = "private", "不公開"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        verbose_name="使用者",
    )
    display_name = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="顯示名稱",
    )
    bio = models.TextField(
        blank=True,
        max_length=500,
        verbose_name="自我介紹",
    )
    avatar_url = models.URLField(
        blank=True,
        verbose_name="頭像網址",
    )
    avatar = UserUploadsFileField(
        upload_to="avatars/%Y/%m/",
        blank=True,
        verbose_name="頭像",
    )
    gender = models.CharField(max_length=12, choices=Gender.choices, blank=True, verbose_name="性別")
    birth_date = models.DateField(null=True, blank=True, verbose_name="生日")
    interests = models.ManyToManyField(
        "chillme.Tag",
        blank=True,
        related_name="interested_profiles",
        verbose_name="感興趣標籤",
    )

    class Meta:
        verbose_name = "使用者個人資料"
        verbose_name_plural = "使用者個人資料"

    def __str__(self):
        return self.display_name or self.user.username

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = timezone.localdate()
        return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
