
from django.conf import settings
from django.db import models
from django.db.models import Q
import secrets
import string

from apps.storage_fields import UserUploadsFileField


def generate_club_code():
    return "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))


class LineGroup(models.Model):
    group_id = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="LINE 群組 ID"
    )
    display_name = models.CharField(
        max_length=100,
        verbose_name="群組顯示名稱"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="建立時間"
    )

    class Meta:
        verbose_name = "LINE 群組"
        verbose_name_plural = "LINE 群組"

    def __str__(self):
        return self.display_name


class Tag(models.Model):
    name = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="標籤名稱"
    )

    class Meta:
        verbose_name = "活動標籤"
        verbose_name_plural = "活動標籤"

    def __str__(self):
        return self.name


class Event(models.Model):
    class RegionType(models.TextChoices):
        TAIWAN = "taiwan", "台灣"
        OVERSEAS = "overseas", "國外"
        ONLINE = "online", "線上"

    club = models.ForeignKey(
        "Club", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="events", verbose_name="所屬俱樂部",
    )
    name = models.CharField(
        max_length=100,
        verbose_name="活動名稱"
    )
    code = models.CharField(
        max_length=12,
        unique=True,
        verbose_name="活動代碼"
    )

    # Week 7：記錄活動建立者
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_events",
        verbose_name="建立者",
    )

    line_group = models.OneToOneField(
        LineGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="event",
        verbose_name="LINE 群組",
    )
    tags = models.ManyToManyField(
        Tag,
        related_name="events",
        blank=True,
        verbose_name="活動標籤",
    )
    description = models.TextField(blank=True, verbose_name="活動說明")
    event_at = models.DateTimeField(null=True, blank=True, verbose_name="活動時間")
    location = models.CharField(max_length=150, blank=True, verbose_name="活動地點")
    region_type = models.CharField(max_length=12, choices=RegionType.choices, default=RegionType.TAIWAN)
    region_city = models.CharField(max_length=40, blank=True, verbose_name="縣市／國家")
    region_district = models.CharField(max_length=40, blank=True, verbose_name="行政區／城市")
    capacity = models.PositiveIntegerField(null=True, blank=True, verbose_name="人數上限")
    requires_approval = models.BooleanField(default=False, verbose_name="報名需主辦審核")
    line_group_url = models.URLField(blank=True, verbose_name="LINE 群組邀請連結")
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="建立時間"
    )

    class Meta:
        verbose_name = "揪團活動"
        verbose_name_plural = "揪團活動"
        ordering = ("-created_at",)

    def __str__(self):
        return self.name


class Registration(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待審核"
        ACTIVE = "active", "有效"
        CANCELLED = "cancelled", "已取消"
        ATTENDED = "attended", "已出席"
        NO_SHOW = "no_show", "未出席"

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="registrations",
        verbose_name="所屬活動",
    )
    participant_name = models.CharField(
        max_length=100,
        verbose_name="報名者姓名",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="event_registrations",
        null=True,
        blank=True,
        verbose_name="報名使用者",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="報名時間",
    )
    status = models.CharField(
        max_length=12,
        choices=Status.choices,
        default=Status.ACTIVE,
        verbose_name="報名狀態",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True, verbose_name="取消時間")

    class Meta:
        verbose_name = "報名紀錄"
        verbose_name_plural = "報名紀錄"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("event", "user"),
                condition=Q(user__isnull=False),
                name="unique_user_registration_per_event",
            ),
        ]

    def __str__(self):
        return f"{self.event.name}｜{self.participant_name}"


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=120)
    body = models.CharField(max_length=280, blank=True)
    link = models.CharField(max_length=300, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.user}｜{self.title}"


class EventPhoto(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="photos")
    uploader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    image = UserUploadsFileField(upload_to="events/photos/%Y/%m/", verbose_name="活動照片")
    caption = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)


class EventFavorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="event_favorites")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="favorites")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("user", "event"), name="unique_event_favorite")]
        ordering = ("-created_at",)


class ActivityEvaluation(models.Model):
    registration = models.ForeignKey(
        Registration,
        on_delete=models.CASCADE,
        related_name="evaluations",
        verbose_name="對應報名",
    )
    evaluator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="given_activity_evaluations",
        verbose_name="評價者",
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_activity_evaluations",
        verbose_name="受評者",
    )
    cooperation_smooth = models.BooleanField(verbose_name="合作或溝通順暢")
    event_occurred_as_arranged = models.BooleanField(
        null=True,
        blank=True,
        verbose_name="活動如約進行",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="提交時間")

    class Meta:
        verbose_name = "活動互評"
        verbose_name_plural = "活動互評"
        constraints = [
            models.UniqueConstraint(
                fields=("registration", "evaluator"),
                name="unique_activity_evaluation_per_registration_evaluator",
            ),
        ]

    def __str__(self):
        return f"{self.registration}｜{self.evaluator}"


class PersonalScheduleEntry(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="personal_schedule_entries")
    title = models.CharField(max_length=100)
    scheduled_at = models.DateTimeField()
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("scheduled_at",)

    def __str__(self):
        return self.title


class Club(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="俱樂部名稱")
    code = models.CharField(max_length=6, unique=True, default=generate_club_code, editable=False, verbose_name="俱樂部代碼")
    description = models.TextField(blank=True, verbose_name="俱樂部介紹")
    leader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="led_clubs", verbose_name="團長")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return self.name


class ClubMembership(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待審核"
        ACTIVE = "active", "會員"
        REJECTED = "rejected", "未通過"

    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_memberships")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("club", "user"), name="unique_club_membership")]


class ClubPost(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="posts")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=150)
    content = models.TextField()
    is_announcement = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-is_announcement", "-created_at")


class ClubMessage(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at",)


class ClubPhoto(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="photos")
    uploader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    image = UserUploadsFileField(upload_to="clubs/photos/%Y/%m/", blank=True, verbose_name="照片")
    image_url = models.URLField(blank=True, verbose_name="照片網址")
    caption = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)


class ClubMonthlyAward(models.Model):
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name="monthly_awards")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="club_awards")
    month = models.DateField(verbose_name="結算月份")
    rank = models.PositiveSmallIntegerField(choices=[(1, "金牌"), (2, "銀牌"), (3, "銅牌")])
    points = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("club", "user", "month"), name="unique_club_monthly_award")]
        ordering = ("-month", "rank")
