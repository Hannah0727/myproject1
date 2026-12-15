"""Background jobs for the activity and registration features."""

from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

from .models import Club, ClubMonthlyAward, ClubPost, ClubPhoto, Event, Registration


def send_registration_notification(event_id: int, user_id: int, approved: bool) -> dict[str, str | int]:
    event = Event.objects.get(pk=event_id)
    user = get_user_model().objects.get(pk=user_id)
    if not user.email:
        return {"status": "skipped", "reason": "user_has_no_email"}
    event_time = event.event_at.strftime("%Y/%m/%d %H:%M") if event.event_at else "尚未設定"
    state = "報名成功" if approved else "報名審核中"
    text = f"{user.get_username()}，你的「{event.name}」{state}。\n\n活動時間：{event_time}\n活動地點：{event.location or '尚未設定'}\n\n揪命啊"
    message = EmailMultiAlternatives(f"{state}｜{event.name}", text, to=[user.email])
    return {"status": "sent", "sent_count": message.send(), "event_id": event.id}


@shared_task
def test_celery_task(message: str) -> dict[str, str]:
    """Return a JSON-serializable value to verify the Celery setup."""
    return {
        "status": "success",
        "message": message,
    }


@shared_task
def send_registration_confirmation(event_id: int, user_id: int) -> dict[str, str | int]:
    """Send a Resend confirmation email after a user joins an event."""
    event = Event.objects.get(pk=event_id)
    user = get_user_model().objects.get(pk=user_id)

    if not user.email:
        return {"status": "skipped", "reason": "user_has_no_email"}
    event_time = (
        event.event_at.strftime("%Y/%m/%d %H:%M")
        if event.event_at
        else "尚未設定"
    )
    subject = f"報名成功｜{event.name}"
    text = (
            f"{user.get_username()}，你已成功報名「{event.name}」。\n\n"
            f"活動時間：{event_time}\n"
            f"活動地點：{event.location or '尚未設定'}\n\n"
            "期待和你一起出發！\n揪命啊"
    )
    html = render_to_string("chillme/email/registration_confirmation.html", {
        "event": event, "event_time": event_time, "user": user,
    })
    message = EmailMultiAlternatives(subject, text, to=[user.email])
    message.attach_alternative(html, "text/html")
    return {"status": "sent", "sent_count": message.send(), "event_id": event.id}


@shared_task
def send_registration_pending_email(event_id: int, user_id: int) -> dict[str, str | int]:
    return send_registration_notification(event_id, user_id, approved=False)


@shared_task
def finalize_club_monthly_awards() -> int:
    from collections import defaultdict
    from django.utils import timezone
    today = timezone.localdate()
    month_end = today.replace(day=1)
    previous_month = (month_end.replace(day=1) - timezone.timedelta(days=1)).replace(day=1)
    created = 0
    for club in Club.objects.all():
        # A podium is a monthly snapshot.  Once it exists, a retried beat task
        # must not recompute it from later activity or add a fourth recipient.
        if ClubMonthlyAward.objects.filter(club=club, month=previous_month).exists():
            continue
        points = defaultdict(int)
        for registration in Registration.objects.filter(event__club=club, event__event_at__date__gte=previous_month, event__event_at__date__lt=month_end, status=Registration.Status.ATTENDED, user__isnull=False): points[registration.user_id] += 10
        for event in Event.objects.filter(club=club, event_at__date__gte=previous_month, event_at__date__lt=month_end): points[event.owner_id] += 15
        for photo in ClubPhoto.objects.filter(club=club, created_at__date__gte=previous_month, created_at__date__lt=month_end): points[photo.uploader_id] += 3
        for post in ClubPost.objects.filter(club=club, created_at__date__gte=previous_month, created_at__date__lt=month_end): points[post.author_id] += 3
        for rank, (user_id, score) in enumerate(sorted(points.items(), key=lambda item: (-item[1], item[0]))[:3], 1):
            _, was_created = ClubMonthlyAward.objects.get_or_create(club=club, user_id=user_id, month=previous_month, defaults={"rank": rank, "points": score})
            created += int(was_created)
    return created
