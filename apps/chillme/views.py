
import calendar
import logging
from collections import defaultdict
from types import SimpleNamespace
from datetime import datetime, time, timedelta
from hashlib import sha256

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.core.cache import cache
from django.core.exceptions import ObjectDoesNotExist
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import IntegrityError, transaction
from django.db.models import Count, F, Prefetch, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.utils import timezone

from .models import (ActivityEvaluation, Club, ClubMembership, ClubMessage, ClubMonthlyAward, ClubPhoto,
                     ClubPost, Event, EventFavorite, EventPhoto, Notification, PersonalScheduleEntry, Registration, Tag)
from apps.accounts.models import UserProfile
from .tasks import send_registration_confirmation, send_registration_pending_email


EVENT_LIST_CACHE_VERSION_KEY = "chillme:event-list:version"
EVENT_LIST_CACHE_KEY_PREFIX = "chillme:event-list:data-v3"
TAIWAN_CITY_ALIASES = {
    "台北": "台北市", "台北市": "台北市", "新北": "新北市", "新北市": "新北市",
    "基隆": "基隆市", "基隆市": "基隆市", "桃園": "桃園市", "桃園市": "桃園市",
    "新竹": "新竹市", "新竹市": "新竹市", "新竹縣": "新竹縣", "苗栗": "苗栗縣", "苗栗縣": "苗栗縣",
    "台中": "台中市", "台中市": "台中市", "彰化": "彰化縣", "彰化縣": "彰化縣",
    "南投": "南投縣", "南投縣": "南投縣", "雲林": "雲林縣", "雲林縣": "雲林縣",
    "嘉義": "嘉義市", "嘉義市": "嘉義市", "嘉義縣": "嘉義縣", "台南": "台南市", "台南市": "台南市",
    "高雄": "高雄市", "高雄市": "高雄市", "屏東": "屏東縣", "屏東縣": "屏東縣",
    "宜蘭": "宜蘭縣", "宜蘭縣": "宜蘭縣", "花蓮": "花蓮縣", "花蓮縣": "花蓮縣",
    "台東": "台東縣", "台東縣": "台東縣", "澎湖": "澎湖縣", "澎湖縣": "澎湖縣",
    "金門": "金門縣", "金門縣": "金門縣", "連江": "連江縣", "連江縣": "連江縣", "馬祖": "連江縣",
}
CREDIT_WINDOW = timedelta(days=7)
logger = logging.getLogger(__name__)


def club_member_or_404(request, club_id):
    club = get_object_or_404(Club.objects.select_related("leader"), id=club_id)
    if request.user != club.leader and not ClubMembership.objects.filter(
        club=club, user=request.user, status=ClubMembership.Status.ACTIVE
    ).exists():
        from django.http import Http404
        raise Http404("只有俱樂部會員可以查看這個內容。")
    return club


def club_monthly_leaderboard(club):
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    points, attendance = defaultdict(int), defaultdict(int)
    registrations = Registration.objects.filter(
        event__club=club, event__event_at__gte=month_start, event__event_at__lte=now,
        status=Registration.Status.ATTENDED, user__isnull=False,
    ).select_related("user__profile")
    for registration in registrations:
        points[registration.user_id] += 10
        attendance[registration.user_id] += 1
    for event in Event.objects.filter(club=club, event_at__gte=month_start, event_at__lte=now).select_related("owner__profile"):
        points[event.owner_id] += 15
    for photo in ClubPhoto.objects.filter(club=club, created_at__gte=month_start).select_related("uploader__profile"):
        points[photo.uploader_id] += 3
    for post in ClubPost.objects.filter(club=club, created_at__gte=month_start).select_related("author__profile"):
        points[post.author_id] += 3
    users = {user.id: user for user in get_user_model().objects.filter(id__in=points).select_related("profile")}
    ranking = []
    for user_id, score in sorted(points.items(), key=lambda item: (-item[1], item[0])):
        user = users[user_id]
        ranking.append({"user": user, "points": score, "attendances": attendance[user_id]})
    for index, item in enumerate(ranking):
        item["rank"] = index + 1
        item["badge"] = ("🥇 金牌" if index == 0 else ("🥈 銀牌" if index == 1 else ("🥉 銅牌" if index == 2 else "")))
    return ranking


def club_leaderboard_preview():
    examples = [
        ("小安", 46, 3, "🥇 金牌"),
        ("阿凱", 31, 2, "🥈 銀牌"),
        ("Mia", 18, 1, "🥉 銅牌"),
    ]
    return [
        {"rank": index + 1, "user": SimpleNamespace(username=name, profile=SimpleNamespace(display_name=name)), "points": points, "attendances": attendances, "badge": badge}
        for index, (name, points, attendances, badge) in enumerate(examples)
    ]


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


def event_list_cache_key(version, keyword, page, *, region="", tag="", sort="newest", show_past=False, user_id=None):
    filters = f"{keyword}|{region}|{tag}|{sort}|{int(show_past)}|{user_id or 'public'}"
    filters_hash = sha256(filters.encode()).hexdigest()
    return f"{EVENT_LIST_CACHE_KEY_PREFIX}:v{version}:f{filters_hash}:p{page}"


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
            .prefetch_related("registrations__evaluations", "tags", "photos__uploader"),
            id=event_id,
        )
        if event.club_id and (
            not request.user.is_authenticated or (
                request.user != event.club.leader and not ClubMembership.objects.filter(
                    club=event.club, user=request.user, status=ClubMembership.Status.ACTIVE
                ).exists()
            )
        ):
            from django.http import Http404
            raise Http404("這是俱樂部專屬活動。")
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
                "can_upload_event_photo": request.user.is_authenticated and (request.user == event.owner or event.registrations.filter(user=request.user, status=Registration.Status.ACTIVE).exists()),
                "is_favorited": request.user.is_authenticated and EventFavorite.objects.filter(user=request.user, event=event).exists(),
            },
        )


class EventListView(View):
    def get(self, request):
        keyword = request.GET.get("q", "").strip()
        region = request.GET.get("region", "").strip()
        tag = request.GET.get("tag", "").strip()
        show_past = request.GET.get("past") == "1"
        events = Event.objects.select_related("owner").annotate(
            registration_count=Count(
                "registrations",
                filter=Q(registrations__status=Registration.Status.ACTIVE),
            ),
        ).order_by("-created_at")
        if request.user.is_authenticated:
            events = events.filter(Q(club__isnull=True) | Q(club__leader=request.user) | Q(club__memberships__user=request.user, club__memberships__status=ClubMembership.Status.ACTIVE)).distinct()
        else:
            events = events.filter(club__isnull=True)

        if keyword:
            events = events.filter(Q(name__icontains=keyword) | Q(tags__name__icontains=keyword)).distinct()
        region_groups = {"北部": ["台北市", "新北市", "基隆市", "桃園市", "新竹市", "新竹縣", "苗栗縣"], "中部": ["台中市", "彰化縣", "南投縣", "雲林縣"], "南部": ["嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣"], "東部與離島": ["宜蘭縣", "花蓮縣", "台東縣", "澎湖縣", "金門縣", "連江縣"]}
        special_regions = {"國外": Event.RegionType.OVERSEAS, "線上": Event.RegionType.ONLINE}
        if region in region_groups:
            events = events.filter(region_city__in=region_groups[region])
        elif region in special_regions:
            events = events.filter(region_type=special_regions[region])
        elif region:
            events = events.filter(Q(region_city__icontains=region) | Q(region_type=region))
        if show_past:
            events = events.filter(event_at__lt=timezone.now())
        else:
            events = events.filter(Q(event_at__isnull=True) | Q(event_at__gte=timezone.now()))

        context = {
            "events": events,
            "keyword": keyword,
        }

        return render(
            request,
            "chillme/event_list.html",
            {"keyword": keyword, "region": region, "tag": tag, "tags": Tag.objects.all(), "sort": request.GET.get("sort", "newest"), "show_past": show_past}
        )


class EventListDataView(View):
    page_size = 10

    def get(self, request):
        keyword = request.GET.get("q", "").strip()
        region = request.GET.get("region", "").strip()
        tag = request.GET.get("tag", "").strip()
        show_past = request.GET.get("past") == "1"
        requested_page = request.GET.get("page", 1)
        sort = request.GET.get("sort", "newest")
        candidate_page = normalized_requested_page(requested_page)
        cache_version = get_event_list_cache_version()
        cache_key = None

        if cache_version is not None and candidate_page is not None:
            cache_key = event_list_cache_key(
                cache_version,
                keyword,
                candidate_page,
                region=region, tag=tag, sort=sort, show_past=show_past,
                user_id=request.user.id if request.user.is_authenticated else None,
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
        if request.user.is_authenticated:
            events = events.filter(Q(club__isnull=True) | Q(club__leader=request.user) | Q(club__memberships__user=request.user, club__memberships__status=ClubMembership.Status.ACTIVE)).distinct()
        else:
            events = events.filter(club__isnull=True)

        if keyword:
            events = events.filter(Q(name__icontains=keyword) | Q(tags__name__icontains=keyword)).distinct()
        if tag:
            events = events.filter(tags__name=tag)
        region_groups = {"北部": ["台北市", "新北市", "基隆市", "桃園市", "新竹市", "新竹縣", "苗栗縣"], "中部": ["台中市", "彰化縣", "南投縣", "雲林縣"], "南部": ["嘉義市", "嘉義縣", "台南市", "高雄市", "屏東縣"], "東部與離島": ["宜蘭縣", "花蓮縣", "台東縣", "澎湖縣", "金門縣", "連江縣"]}
        special_regions = {"國外": Event.RegionType.OVERSEAS, "線上": Event.RegionType.ONLINE}
        if region in region_groups:
            events = events.filter(region_city__in=region_groups[region])
        elif region in special_regions:
            events = events.filter(region_type=special_regions[region])
        elif region:
            events = events.filter(Q(region_city__icontains=region) | Q(region_type=region))
        if sort == "soonest": events = events.order_by("event_at", "-created_at")
        elif sort == "popular": events = events.order_by("-registration_count", "-created_at")
        if show_past:
            events = events.filter(event_at__lt=timezone.now())
        else:
            events = events.filter(Q(event_at__isnull=True) | Q(event_at__gte=timezone.now()))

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
                region=region, tag=tag, sort=sort, show_past=show_past,
                user_id=request.user.id if request.user.is_authenticated else None,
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
                "region": " · ".join(part for part in [event.region_city, event.region_district] if part) or event.get_region_type_display(),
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
            {"tags": Tag.objects.all(), "clubs": Club.objects.filter(Q(leader=request.user) | Q(memberships__user=request.user, memberships__status=ClubMembership.Status.ACTIVE)).distinct()}
        )

    def post(self, request):
        name = request.POST.get("name", "").strip()
        code = request.POST.get("code", "").strip()
        description = request.POST.get("description", "").strip()
        event_at = request.POST.get("event_at", "").strip()
        location = request.POST.get("location", "").strip()
        region_type = request.POST.get("region_type", Event.RegionType.TAIWAN)
        if region_type not in Event.RegionType.values:
            region_type = Event.RegionType.TAIWAN
        region_city = request.POST.get("region_city", "").strip()
        region_district = request.POST.get("region_district", "").strip()
        capacity = request.POST.get("capacity", "").strip()
        requires_approval = request.POST.get("requires_approval") == "on"
        line_group_url = request.POST.get("line_group_url", "").strip()
        selected_tag_ids = request.POST.getlist("tags")
        club_id = request.POST.get("club", "").strip()

        context = {
            "tags": Tag.objects.all(),
            "name": name,
            "code": code,
            "description": description,
            "event_at": event_at,
            "location": location,
            "region_type": region_type, "region_city": region_city, "region_district": region_district,
            "capacity": capacity,
            "selected_tag_ids": selected_tag_ids, "clubs": Club.objects.filter(Q(leader=request.user) | Q(memberships__user=request.user, memberships__status=ClubMembership.Status.ACTIVE)).distinct(), "club_id": club_id,
        }

        if region_type == Event.RegionType.TAIWAN:
            region_city = TAIWAN_CITY_ALIASES.get(region_city, "")
            context["region_city"] = region_city
            if not region_city:
                context["error"] = "台灣活動請填寫正確的縣市，例如台北市、新竹縣或花蓮縣。"
                return render(request, self.template_name, context, status=400)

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
            region_type=region_type,
            region_city=region_city,
            region_district=region_district,
            capacity=capacity_value,
            requires_approval=requires_approval,
            line_group_url=line_group_url,
            club=Club.objects.filter(id=club_id).filter(Q(leader=request.user) | Q(memberships__user=request.user, memberships__status=ClubMembership.Status.ACTIVE)).distinct().first() if club_id else None,
        )

        event.tags.set(selected_tags)

        return redirect(
            "chillme:event-detail",
            event_id=event.id
        )


class ClubListView(LoginRequiredMixin, View):
    def get(self, request):
        clubs = Club.objects.select_related("leader").prefetch_related(
            Prefetch(
                "memberships",
                queryset=ClubMembership.objects.filter(status=ClubMembership.Status.ACTIVE).select_related("user", "user__profile"),
                to_attr="active_member_list",
            ),
            Prefetch(
                "events",
                queryset=Event.objects.filter(Q(event_at__isnull=True) | Q(event_at__gte=timezone.now())).order_by("event_at", "-created_at"),
                to_attr="upcoming_event_list",
            ),
        ).annotate(member_count=Count("memberships", filter=Q(memberships__status=ClubMembership.Status.ACTIVE)))
        return render(request, "chillme/club_list.html", {"clubs": clubs})


class ClubCodeLookupView(LoginRequiredMixin, View):
    def post(self, request):
        code = request.POST.get("code", "").strip().upper()
        club = Club.objects.filter(code=code).first()
        if club:
            return redirect("chillme:club-detail", club_id=club.id)
        messages.error(request, "找不到這個俱樂部代碼，請再確認一次。")
        return redirect("chillme:club-list")


class ClubCreateView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, "chillme/club_create.html")

    def post(self, request):
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        if not name:
            messages.error(request, "請填寫俱樂部名稱。")
            return render(request, "chillme/club_create.html", {"name": name, "description": description}, status=400)
        if Club.objects.filter(name=name).exists():
            messages.error(request, "這個俱樂部名稱已被使用。")
            return render(request, "chillme/club_create.html", {"name": name, "description": description}, status=400)
        club = Club.objects.create(name=name, description=description, leader=request.user)
        ClubMembership.objects.create(club=club, user=request.user, status=ClubMembership.Status.ACTIVE)
        messages.success(request, "俱樂部已建立，你是團長！")
        return redirect("chillme:club-detail", club_id=club.id)


class ClubDetailView(LoginRequiredMixin, View):
    def get(self, request, club_id):
        club = get_object_or_404(Club.objects.select_related("leader"), id=club_id)
        membership = ClubMembership.objects.filter(club=club, user=request.user).first()
        is_member = request.user == club.leader or (membership and membership.status == ClubMembership.Status.ACTIVE)
        context = {"club": club, "membership": membership, "is_member": is_member, "is_leader": request.user == club.leader}
        if is_member:
            leaderboard = club_monthly_leaderboard(club)
            members = club.memberships.select_related("user").filter(status=ClubMembership.Status.ACTIVE)
            upcoming_events = club.events.select_related("owner").filter(
                Q(event_at__isnull=True) | Q(event_at__gte=timezone.now())
            ).order_by("event_at", "-created_at")[:4]
            context.update({
                "members": members,
                "member_count": members.count(),
                "pending_memberships": club.memberships.select_related("user").filter(status=ClubMembership.Status.PENDING) if request.user == club.leader else [],
                "pending_member_count": club.memberships.filter(status=ClubMembership.Status.PENDING).count() if request.user == club.leader else 0,
                "posts": club.posts.select_related("author")[:12],
                "messages": club.messages.select_related("author").order_by("-created_at")[:50][::-1],
                "photos": club.photos.select_related("uploader")[:8],
                "upcoming_events": upcoming_events,
                "club_event_count": club.events.count(),
                "leaderboard": leaderboard or club_leaderboard_preview(),
                "leaderboard_preview": not bool(leaderboard),
            })
        return render(request, "chillme/club_detail.html", context)


class ClubJoinView(LoginRequiredMixin, View):
    def post(self, request, club_id):
        club = get_object_or_404(Club, id=club_id)
        membership, created = ClubMembership.objects.get_or_create(club=club, user=request.user, defaults={"status": ClubMembership.Status.PENDING})
        if not created and membership.status == ClubMembership.Status.REJECTED:
            membership.status = ClubMembership.Status.PENDING
            membership.save(update_fields=["status"])
        messages.info(request, "入會申請已送出，等待團長審核。")
        return redirect("chillme:club-detail", club_id=club.id)


class ClubMembershipApprovalView(LoginRequiredMixin, View):
    def post(self, request, club_id, membership_id):
        club = get_object_or_404(Club, id=club_id, leader=request.user)
        membership = get_object_or_404(ClubMembership, id=membership_id, club=club, status=ClubMembership.Status.PENDING)
        membership.status = ClubMembership.Status.ACTIVE if request.POST.get("decision") == "approve" else ClubMembership.Status.REJECTED
        membership.save(update_fields=["status"])
        return redirect("chillme:club-detail", club_id=club.id)


class ClubCodeRegenerateView(LoginRequiredMixin, View):
    def post(self, request, club_id):
        club = get_object_or_404(Club, id=club_id, leader=request.user)
        from .models import generate_club_code
        code = generate_club_code()
        while Club.objects.filter(code=code).exists():
            code = generate_club_code()
        club.code = code
        club.save(update_fields=["code"])
        messages.success(request, "新的俱樂部代碼已產生，舊代碼已失效。")
        return redirect("chillme:club-detail", club_id=club.id)


class ClubPostCreateView(LoginRequiredMixin, View):
    def post(self, request, club_id):
        club = club_member_or_404(request, club_id)
        title, content = request.POST.get("title", "").strip(), request.POST.get("content", "").strip()
        if title and content:
            ClubPost.objects.create(club=club, author=request.user, title=title, content=content, is_announcement=request.POST.get("is_announcement") == "on" and request.user == club.leader)
        return redirect("chillme:club-detail", club_id=club.id)


class ClubMessageCreateView(LoginRequiredMixin, View):
    def post(self, request, club_id):
        club = club_member_or_404(request, club_id)
        content = request.POST.get("content", "").strip()
        if content:
            ClubMessage.objects.create(club=club, author=request.user, content=content)
        return redirect("chillme:club-detail", club_id=club.id)


class ClubPhotoCreateView(LoginRequiredMixin, View):
    def post(self, request, club_id):
        club = club_member_or_404(request, club_id)
        image = request.FILES.get("image")
        if not image:
            messages.error(request, "請選擇一張圖片。")
        elif not image.content_type.startswith("image/"):
            messages.error(request, "請上傳圖片檔案。")
        elif image.size > 10 * 1024 * 1024:
            messages.error(request, "圖片大小不可超過 10MB。")
        else:
            ClubPhoto.objects.create(club=club, uploader=request.user, image=image, caption=request.POST.get("caption", "").strip())
        return redirect("chillme:club-detail", club_id=club.id)


class EventRegistrationView(LoginRequiredMixin, View):
    def post(self, request, event_id):
        notification = None
        with transaction.atomic():
            event = get_object_or_404(Event.objects.select_for_update(), id=event_id)
            if event.club_id and request.user != event.club.leader and not ClubMembership.objects.filter(
                club=event.club,
                user=request.user,
                status=ClubMembership.Status.ACTIVE,
            ).exists():
                messages.error(request, "這是俱樂部專屬活動，加入並通過審核後才能報名。")
                return redirect("chillme:event-list")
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
                detail_url = reverse("chillme:event-detail", kwargs={"event_id": event.id})
                Notification.objects.create(
                    user=request.user,
                    title="報名審核中" if event.requires_approval else "報名成功！",
                    body=f"「{event.name}」" + ("正在等待主辦人審核。" if event.requires_approval else "已加入你的行程。"),
                    link=detail_url,
                )
                if event.owner != request.user:
                    Notification.objects.create(
                        user=event.owner,
                        title="有人報名你的活動",
                        body=f"{participant_name} 報名了「{event.name}」。",
                        link=detail_url,
                    )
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
        registration = Registration.objects.filter(
            event_id=event_id,
            user=request.user,
            status__in=[Registration.Status.PENDING, Registration.Status.ACTIVE],
        ).select_related("event__owner").first()
        if registration:
            registration.status = Registration.Status.CANCELLED
            registration.cancelled_at = timezone.now()
            registration.save(update_fields=["status", "cancelled_at"])
            if registration.event.owner != request.user:
                Notification.objects.create(
                    user=registration.event.owner,
                    title="有人取消報名",
                    body=f"{registration.participant_name} 取消了「{registration.event.name}」。",
                    link=reverse("chillme:event-detail", kwargs={"event_id": event_id}),
                )
        return redirect("chillme:event-detail", event_id=event_id)


class EventPhotoCreateView(LoginRequiredMixin, View):
    def post(self, request, event_id):
        event = get_object_or_404(Event, id=event_id)
        allowed = request.user == event.owner or event.registrations.filter(user=request.user, status=Registration.Status.ACTIVE).exists()
        image = request.FILES.get("image")
        if not allowed:
            messages.error(request, "只有主辦人或已報名者可以上傳活動照片。")
        elif not image or not image.content_type.startswith("image/") or image.size > 10 * 1024 * 1024:
            messages.error(request, "請上傳 10MB 以下的圖片檔案。")
        else:
            EventPhoto.objects.create(event=event, uploader=request.user, image=image, caption=request.POST.get("caption", "").strip())
            messages.success(request, "照片已加入活動回憶！")
        return redirect("chillme:event-detail", event_id=event_id)


class EventFavoriteToggleView(LoginRequiredMixin, View):
    def post(self, request, event_id):
        event = get_object_or_404(Event, id=event_id)
        favorite = EventFavorite.objects.filter(user=request.user, event=event)
        if favorite.exists():
            favorite.delete()
            messages.info(request, "已從收藏移除。")
        else:
            EventFavorite.objects.create(user=request.user, event=event)
            messages.success(request, "已收藏活動，可在個人檔案查看。")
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
                Notification.objects.create(user=registration.user, title="報名已核准！", body=f"你可以參加「{event.name}」了。", link=reverse("chillme:event-detail", kwargs={"event_id": event.id}))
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
                Notification.objects.create(user=registration.user, title="報名未通過", body=f"「{event.name}」的報名未獲核准。", link=reverse("chillme:event-detail", kwargs={"event_id": event.id}))
        return redirect("chillme:event-detail", event_id=event_id)


class NotificationCenterView(LoginRequiredMixin, View):
    def get(self, request):
        notifications = Notification.objects.filter(user=request.user)
        return render(request, "chillme/notification_center.html", {"notifications": notifications})


class NotificationReadView(LoginRequiredMixin, View):
    def post(self, request, notification_id):
        notification = get_object_or_404(Notification, id=notification_id, user=request.user)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return redirect(notification.link or "chillme:notification-center")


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
        profile = self.get_profile(request.user)
        return render(request, self.template_name, {
            "profile": profile,
            "tags": Tag.objects.all(),
            "favorite_events": Event.objects.filter(favorites__user=request.user).select_related("owner").order_by("event_at")[:12],
            "activity_history": Registration.objects.filter(user=request.user).select_related("event").exclude(status=Registration.Status.CANCELLED).order_by("-created_at")[:12],
            "participation_count": Registration.objects.filter(user=request.user, status__in=[Registration.Status.ACTIVE, Registration.Status.ATTENDED]).count(),
            "credit_summary": public_credit_summary(request.user),
            "clubs": Club.objects.filter(Q(leader=request.user) | Q(memberships__user=request.user, memberships__status=ClubMembership.Status.ACTIVE)).distinct(),
            "club_awards": ClubMonthlyAward.objects.filter(user=request.user).select_related("club")[:12],
        })

    def post(self, request):
        profile = self.get_profile(request.user)
        profile.display_name = request.POST.get("display_name", "").strip()[:50]
        profile.bio = request.POST.get("bio", "").strip()[:500]
        profile.interests.set(Tag.objects.filter(id__in=request.POST.getlist("interests")))
        gender = request.POST.get("gender", "")
        profile.gender = gender if gender in dict(UserProfile.Gender.choices) else ""
        from django.utils.dateparse import parse_date
        birth_date = parse_date(request.POST.get("birth_date", ""))
        profile.birth_date = birth_date
        avatar = request.FILES.get("avatar")
        if avatar and avatar.content_type.startswith("image/") and avatar.size <= 10 * 1024 * 1024:
            profile.avatar = avatar
            profile.save(update_fields=["display_name", "bio", "gender", "birth_date", "avatar"])
        else:
            profile.save(update_fields=["display_name", "bio", "gender", "birth_date"])
        return redirect("chillme:my-profile")


class DashboardView(LoginRequiredMixin, View):
    def get(self, request):
        profile = UserProfile.objects.get_or_create(user=request.user)[0]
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
                "profile": profile,
                "favorite_events": Event.objects.filter(favorites__user=request.user).order_by("event_at")[:3],
                "participation_count": Registration.objects.filter(user=request.user, status__in=[Registration.Status.ACTIVE, Registration.Status.ATTENDED]).count(),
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
