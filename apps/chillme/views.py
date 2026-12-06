
import calendar
import logging
from datetime import datetime, time, timedelta
from hashlib import sha256

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.core.cache import cache
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.utils import timezone

from .models import ActivityEvaluation, Event, PersonalScheduleEntry, Registration, Tag
from apps.accounts.models import UserProfile
from .tasks import send_registration_confirmation, send_registration_pending_email


EVENT_LIST_CACHE_VERSION_KEY = "chillme:event-list:version"
EVENT_LIST_CACHE_KEY_PREFIX = "chillme:event-list:data-v2"
CREDIT_WINDOW = timedelta(days=7)
logger = logging.getLogger(__name__)


def credit_window_is_open(event, now=None):
    now = now or timezone.now()
    return event.event_at is not None and event.event_at <= now <= event.event_at + CREDIT_WINDOW


def public_credit_summary(user, now=None):
    now = now or timezone.now()
    confirmed = Registration.objects.filter(user=user, status__in=[
        Registration.Status.ATTENDED, Registration.Status.NO_SHOW,
    ])
    attended = confirmed.filter(status=Registration.Status.ATTENDED).count()
    attendance_total = confirmed.count()
    recent_start = now - timedelta(days=90)
    recent = Registration.objects.filter(user=user, event__event_at__gte=recent_start, event__event_at__lte=now)
    late_cancelled = recent.filter(
        status=Registration.Status.CANCELLED,
        cancelled_at__gt=F("event__event_at") - timedelta(hours=24),
    )
    active_started = recent.filter(status=Registration.Status.ACTIVE)
    cancellation_total = late_cancelled.count() + active_started.count()
    return {
        "completed_participations": attended,
        "attendance_rate": (attended / attendance_total * 100) if attendance_total else None,
        "recent_cancellation_rate": (late_cancelled.count() / cancellation_total * 100) if cancellation_total else None,
        "organized_event_count": Event.objects.filter(owner=user, event_at__lte=now).count(),
    }


def get_event_list_cache_version():
    try:
        version = cache.get(EVENT_LIST_CACHE_VERSION_KEY)
        if version is None:
            cache.add(EVENT_LIST_CACHE_VERSION_KEY, 1)
            version = cache.get(EVENT_LIST_CACHE_VERSION_KEY, 1)
        return int(version)
    except Exception:
        return None


def advance_event_list_cache_version():
    try:
        if not cache.add(EVENT_LIST_CACHE_VERSION_KEY, 2):
            cache.incr(EVENT_LIST_CACHE_VERSION_KEY)
    except Exception:
        pass


def event_list_cache_key(version, keyword, page):
    keyword_hash = sha256(keyword.encode()).hexdigest()
    return f"{EVENT_LIST_CACHE_KEY_PREFIX}:v{version}:q{keyword_hash}:p{page}"


def normalized_requested_page(value):
    try:
        page = int(value)
    except (TypeError, ValueError):
        return None
    return page if page > 0 else None


class EventDetailView(View):
    def get(self, request, event_id):
        event = get_object_or_404(
            Event.objects
            .select_related("line_group", "owner")
            .prefetch_related("registrations__evaluations", "tags"),
            id=event_id,
        )
        my_registration = (
            event.registrations.filter(user=request.user).first()
            if request.user.is_authenticated else None
        )
        return render(
            request,
            "chillme/event_detail.html",
            {
                "event": event,
                "active_registrations": event.registrations.filter(status=Registration.Status.ACTIVE),
                "credit_registrations": event.registrations.exclude(status=Registration.Status.CANCELLED),
                "credit_window_open": credit_window_is_open(event),
                "evaluation_deadline_passed": event.event_at is not None and timezone.now() > event.event_at + CREDIT_WINDOW,
                "is_registered": request.user.is_authenticated and event.registrations.filter(
                    user=request.user,
                    status=Registration.Status.ACTIVE,
                ).exists(),
                "is_pending": my_registration is not None and my_registration.status == Registration.Status.PENDING,
                "is_full": event.capacity is not None and event.registrations.filter(
                    status=Registration.Status.ACTIVE,
                ).count() >= event.capacity,
            },
        )


class EventListView(View):
    def get(self, request):
        keyword = request.GET.get("q", "").strip()
        events = Event.objects.select_related("owner").annotate(
            registration_count=Count(
                "registrations",
                filter=Q(registrations__status=Registration.Status.ACTIVE),
            ),
        ).order_by("-created_at")

        if keyword:
            events = events.filter(Q(name__icontains=keyword) | Q(tags__name__icontains=keyword)).distinct()

        context = {
            "events": events,
            "keyword": keyword,
        }

        return render(
            request,
            "chillme/event_list.html",
            {"keyword": keyword}
        )


class EventListDataView(View):
    page_size = 20

    def get(self, request):
        keyword = request.GET.get("q", "").strip()
        requested_page = request.GET.get("page", 1)
        candidate_page = normalized_requested_page(requested_page)
        cache_version = get_event_list_cache_version()
        cache_key = None

        if cache_version is not None and candidate_page is not None:
            cache_key = event_list_cache_key(
                cache_version,
                keyword,
                candidate_page,
            )
            try:
                cached_payload = cache.get(cache_key)
            except Exception:
                cached_payload = None
            if cached_payload is not None:
                return JsonResponse(cached_payload)

        events = Event.objects.select_related("owner").annotate(
            registration_count=Count(
                "registrations",
                filter=Q(registrations__status=Registration.Status.ACTIVE),
            ),
        ).order_by("-created_at")

        if keyword:
            events = events.filter(Q(name__icontains=keyword) | Q(tags__name__icontains=keyword)).distinct()

        paginator = Paginator(events, self.page_size)

        try:
            page = paginator.page(requested_page)
        except PageNotAnInteger:
            page = paginator.page(1)
        except EmptyPage:
            page = paginator.page(paginator.num_pages)

        resolved_cache_key = None
        if cache_version is not None:
            resolved_cache_key = event_list_cache_key(
                cache_version,
                keyword,
                page.number,
            )
            if resolved_cache_key != cache_key:
                try:
                    cached_payload = cache.get(resolved_cache_key)
                except Exception:
                    cached_payload = None
                if cached_payload is not None:
                    return JsonResponse(cached_payload)

        items = []
        for event in page.object_list:
            try:
                owner_name = event.owner.profile.display_name or event.owner.username
            except ObjectDoesNotExist:
                owner_name = event.owner.username

            items.append({
                "id": event.id,
                "name": event.name,
                "code": event.code,
                "owner_name": owner_name,
                "event_at": event.event_at.isoformat() if event.event_at else None,
                "location": event.location,
                "capacity": event.capacity,
                "registration_count": event.registration_count,
                "detail_url": reverse(
                    "chillme:event-detail",
                    kwargs={"event_id": event.id},
                ),
            })

        payload = {
            "items": items,
            "pagination": {
                "page": page.number,
                "total_pages": paginator.num_pages,
                "total_count": paginator.count,
                "has_previous": page.has_previous(),
                "has_next": page.has_next(),
            },
            "query": keyword,
        }

        if resolved_cache_key is not None:
            try:
                cache.set(resolved_cache_key, payload)
            except Exception:
                pass

        return JsonResponse(payload)


class EventCreateView(LoginRequiredMixin, View):
    template_name = "chillme/event_create.html"

    def get(self, request):
        return render(
            request,
            self.template_name,
            {"tags": Tag.objects.all()}
        )

    def post(self, request):
        name = request.POST.get("name", "").strip()
        code = request.POST.get("code", "").strip()
        description = request.POST.get("description", "").strip()
        event_at = request.POST.get("event_at", "").strip()
        location = request.POST.get("location", "").strip()
        capacity = request.POST.get("capacity", "").strip()
        requires_approval = request.POST.get("requires_approval") == "on"
        line_group_url = request.POST.get("line_group_url", "").strip()
        selected_tag_ids = request.POST.getlist("tags")

        context = {
            "tags": Tag.objects.all(),
            "name": name,
            "code": code,
            "description": description,
            "event_at": event_at,
            "location": location,
            "capacity": capacity,
            "selected_tag_ids": selected_tag_ids,
        }

        if not name or not code or not event_at or not location or not capacity:
            context["error"] = "請完整填寫活動名稱、代碼、時間、地點與人數上限。"
            return render(
                request,
                self.template_name,
                context,
                status=400
            )

        try:
            capacity_value = int(capacity)
        except ValueError:
            capacity_value = 0

        if len(name) > 100 or len(code) > 12 or len(location) > 150 or capacity_value < 1:
            context["error"] = "請確認欄位長度與人數上限（至少 1 人）。"
            return render(
                request,
                self.template_name,
                context,
                status=400
            )

        if Event.objects.filter(code=code).exists():
            context["error"] = "這個活動代碼已經被使用，請更換。"
            return render(
                request,
                self.template_name,
                context,
                status=400
            )

        selected_tags = Tag.objects.filter(
            id__in=selected_tag_ids
        )

        from django.utils.dateparse import parse_datetime
        from django.utils import timezone
        event_at_value = parse_datetime(event_at)
        if event_at_value is None:
            context["error"] = "請輸入正確的活動時間。"
            return render(request, self.template_name, context, status=400)
        if timezone.is_naive(event_at_value):
            event_at_value = timezone.make_aware(event_at_value)

        event = Event.objects.create(
            name=name,
            code=code,
            owner=request.user,
            description=description,
            event_at=event_at_value,
            location=location,
            capacity=capacity_value,
            requires_approval=requires_approval,
            line_group_url=line_group_url,
        )

        event.tags.set(selected_tags)

        return redirect(
            "chillme:event-detail",
            event_id=event.id
        )


class EventRegistrationView(LoginRequiredMixin, View):
    def post(self, request, event_id):
        notification = None
        with transaction.atomic():
            event = get_object_or_404(Event.objects.select_for_update(), id=event_id)
            if event.capacity is not None and event.registrations.filter(
                status=Registration.Status.ACTIVE,
            ).count() >= event.capacity:
                messages.error(request, "這場活動已額滿。")
                return redirect("chillme:event-detail", event_id=event.id)
            try:
                try:
                    participant_name = request.user.profile.display_name or request.user.username
                except ObjectDoesNotExist:
                    participant_name = request.user.username
                desired_status = (
                    Registration.Status.PENDING
                    if event.requires_approval else Registration.Status.ACTIVE
                )
                existing = Registration.objects.filter(event=event, user=request.user).first()
                if existing and existing.status == Registration.Status.CANCELLED:
                    existing.participant_name = participant_name
                    existing.status = desired_status
                    existing.cancelled_at = None
                    existing.save(update_fields=["participant_name", "status", "cancelled_at"])
                elif existing:
                    messages.info(request, "你已經送出過這場活動的報名。")
                    return redirect("chillme:event-detail", event_id=event.id)
                else:
                    Registration.objects.create(
                        event=event,
                        user=request.user,
                        participant_name=participant_name,
                        status=desired_status,
                    )
                notification = (event.id, request.user.id, event.requires_approval)
                if event.requires_approval:
                    messages.success(request, "報名已送出，正在等待主辦審核。")
                else:
                    messages.success(request, "報名成功！你已是正式參加者。")
            except IntegrityError:
                messages.info(request, "你已經送出過這場活動的報名。")
        if notification:
            event_id, user_id, requires_approval = notification
            try:
                if requires_approval:
                    send_registration_pending_email.run(event_id, user_id)
                else:
                    send_registration_confirmation.run(event_id, user_id)
            except Exception:
                logger.exception("Unable to send registration notification")
                messages.warning(request, "報名已完成，但通知信寄送失敗，請稍後到個人中心確認狀態。")
        return redirect("chillme:event-detail", event_id=event_id)


class EventRegistrationCancelView(LoginRequiredMixin, View):
    def post(self, request, event_id):
        Registration.objects.filter(
            event_id=event_id,
            user=request.user,
            status__in=[Registration.Status.PENDING, Registration.Status.ACTIVE],
        ).update(
            status=Registration.Status.CANCELLED,
            cancelled_at=timezone.now(),
        )
        return redirect("chillme:event-detail", event_id=event_id)


class RegistrationApprovalView(LoginRequiredMixin, View):
    def post(self, request, event_id, registration_id):
        with transaction.atomic():
            event = get_object_or_404(
                Event.objects.select_for_update(), id=event_id, owner=request.user,
            )
            registration = get_object_or_404(
                Registration.objects.select_for_update(),
                id=registration_id, event=event, status=Registration.Status.PENDING,
            )
            if request.POST.get("decision") == "approve" and (
                event.capacity is None or event.registrations.filter(status=Registration.Status.ACTIVE).count() < event.capacity
            ):
                registration.status = Registration.Status.ACTIVE
                registration.save(update_fields=["status"])
                try:
                    send_registration_confirmation.run(event.id, registration.user_id)
                except Exception:
                    logger.exception("Unable to send registration approval notification")
                    messages.warning(request, "已同意報名，但通知信寄送失敗。")
            elif request.POST.get("decision") == "approve":
                messages.error(request, "活動已額滿，無法再同意報名。")
            elif request.POST.get("decision") == "reject":
                registration.status = Registration.Status.CANCELLED
                registration.cancelled_at = timezone.now()
                registration.save(update_fields=["status", "cancelled_at"])
        return redirect("chillme:event-detail", event_id=event_id)


class AttendanceConfirmView(LoginRequiredMixin, View):
    def post(self, request, event_id, registration_id):
        event = get_object_or_404(Event, id=event_id, owner=request.user)
        registration = get_object_or_404(
            Registration, id=registration_id, event=event, status=Registration.Status.ACTIVE,
        )
        status = request.POST.get("status")
        if credit_window_is_open(event) and status in (
            Registration.Status.ATTENDED, Registration.Status.NO_SHOW,
        ):
            registration.status = status
            registration.save(update_fields=["status"])
        return redirect("chillme:event-detail", event_id=event_id)


class ActivityEvaluationCreateView(LoginRequiredMixin, View):
    def post(self, request, event_id, registration_id):
        event = get_object_or_404(Event, id=event_id)
        registration = get_object_or_404(Registration, id=registration_id, event=event)
        if not credit_window_is_open(event):
            return redirect("chillme:event-detail", event_id=event_id)
        cooperation = request.POST.get("cooperation_smooth") == "true"
        if request.user == event.owner and registration.status in (
            Registration.Status.ATTENDED, Registration.Status.NO_SHOW,
        ):
            ActivityEvaluation.objects.get_or_create(
                registration=registration, evaluator=request.user,
                defaults={"reviewee": registration.user, "cooperation_smooth": cooperation},
            )
        elif request.user == registration.user and registration.status == Registration.Status.ATTENDED:
            ActivityEvaluation.objects.get_or_create(
                registration=registration, evaluator=request.user,
                defaults={
                    "reviewee": event.owner,
                    "cooperation_smooth": cooperation,
                    "event_occurred_as_arranged": request.POST.get("event_occurred_as_arranged") == "true",
                },
            )
        return redirect("chillme:event-detail", event_id=event_id)


class ActivityCreditView(View):
    def get(self, request, user_id):
        user = get_object_or_404(get_user_model(), id=user_id)
        return render(request, "chillme/activity_credit.html", {
            "credit_user": user,
            "credit_summary": public_credit_summary(user),
        })


class MyProfileView(LoginRequiredMixin, View):
    template_name = "chillme/profile.html"

    def get_profile(self, user):
        return UserProfile.objects.get_or_create(user=user)[0]

    def get(self, request):
        return render(request, self.template_name, {
            "profile": self.get_profile(request.user),
            "credit_summary": public_credit_summary(request.user),
        })

    def post(self, request):
        profile = self.get_profile(request.user)
        profile.display_name = request.POST.get("display_name", "").strip()[:50]
        profile.bio = request.POST.get("bio", "").strip()[:500]
        profile.avatar_url = request.POST.get("avatar_url", "").strip()
        profile.save(update_fields=["display_name", "bio", "avatar_url"])
        return redirect("chillme:my-profile")


class DashboardView(LoginRequiredMixin, View):
    def get(self, request):
        today = timezone.localdate()
        try:
            year = int(request.GET.get("year", today.year))
            month = int(request.GET.get("month", today.month))
            if not 1 <= month <= 12:
                raise ValueError
            current_month = datetime(year, month, 1).date()
        except ValueError:
            current_month = today.replace(day=1)

        next_month = (current_month.replace(day=28) + timedelta(days=4)).replace(day=1)
        previous_month = (current_month - timedelta(days=1)).replace(day=1)
        month_events = Event.objects.filter(
            Q(owner=request.user) | Q(registrations__user=request.user),
            event_at__gte=timezone.make_aware(datetime.combine(current_month, time.min)),
            event_at__lt=timezone.make_aware(datetime.combine(next_month, time.min)),
        ).order_by("event_at").distinct()
        events_by_date = {}
        for event in month_events:
            events_by_date.setdefault(timezone.localtime(event.event_at).date(), []).append(event)
        personal_entries = PersonalScheduleEntry.objects.filter(
            owner=request.user,
            scheduled_at__gte=timezone.make_aware(datetime.combine(current_month, time.min)),
            scheduled_at__lt=timezone.make_aware(datetime.combine(next_month, time.min)),
        )
        for entry in personal_entries:
            events_by_date.setdefault(timezone.localtime(entry.scheduled_at).date(), []).append(entry)

        calendar_weeks = []
        for week in calendar.Calendar(firstweekday=6).monthdatescalendar(
            current_month.year, current_month.month,
        ):
            calendar_weeks.append([
                {"date": day, "is_current_month": day.month == current_month.month, "events": events_by_date.get(day, [])}
                for day in week
            ])
        return render(
            request,
            "chillme/dashboard.html",
            {
                "profile": UserProfile.objects.get_or_create(user=request.user)[0],
                "credit_summary": public_credit_summary(request.user),
                "owned_events": Event.objects.filter(owner=request.user).annotate(
                    active_registration_count=Count(
                        "registrations",
                        filter=Q(registrations__status=Registration.Status.ACTIVE),
                    ),
                ),
                "registered_events": Event.objects.filter(registrations__user=request.user).distinct(),
                "calendar_month": current_month,
                "calendar_weeks": calendar_weeks,
                "calendar_previous_month": previous_month,
                "calendar_next_month": next_month,
            },
        )


class PersonalScheduleEntryCreateView(LoginRequiredMixin, View):
    def post(self, request):
        title = request.POST.get("title", "").strip()
        scheduled_at = request.POST.get("scheduled_at", "").strip()
        from django.utils.dateparse import parse_datetime
        value = parse_datetime(scheduled_at)
        if title and value:
            if timezone.is_naive(value):
                value = timezone.make_aware(value)
            PersonalScheduleEntry.objects.create(owner=request.user, title=title[:100], scheduled_at=value, note=request.POST.get("note", "").strip())
        return redirect("chillme:dashboard")


class PersonalScheduleEntryEditView(LoginRequiredMixin, View):
    def post(self, request, entry_id):
        entry = get_object_or_404(PersonalScheduleEntry, id=entry_id, owner=request.user)
        from django.utils.dateparse import parse_datetime
        value = parse_datetime(request.POST.get("scheduled_at", ""))
        title = request.POST.get("title", "").strip()
        if title and value:
            entry.title, entry.note = title[:100], request.POST.get("note", "").strip()
            entry.scheduled_at = timezone.make_aware(value) if timezone.is_naive(value) else value
            entry.save(update_fields=["title", "note", "scheduled_at"])
        return redirect("chillme:dashboard")


class PersonalScheduleEntryDeleteView(LoginRequiredMixin, View):
    def post(self, request, entry_id):
        get_object_or_404(PersonalScheduleEntry, id=entry_id, owner=request.user).delete()
        return redirect("chillme:dashboard")
