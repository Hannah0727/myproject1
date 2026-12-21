from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from datetime import datetime
from unittest.mock import patch

from .models import (
    ActivityEvaluation, Club, ClubMembership, ClubMonthlyAward, ClubPost,
    Event, PersonalScheduleEntry, Registration,
)
from .tasks import finalize_club_monthly_awards, send_registration_confirmation
from .views import EVENT_LIST_CACHE_VERSION_KEY, public_credit_summary


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "event-list-tests",
        },
    },
    STORAGES={
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    },
)
class EventListDataViewTests(TestCase):
    def setUp(self):
        cache.clear()
        self.owner = get_user_model().objects.create_user(
            username="organizer",
            password="test-password",
        )
        for number in range(21):
            Event.objects.create(
                name=f"羽球活動 {number}",
                code=f"B{number:02d}",
                owner=self.owner,
            )
        Event.objects.create(
            name="桌遊同好會",
            code="BOARD",
            owner=self.owner,
        )

    def test_returns_first_page_with_pagination_metadata(self):
        response = self.client.get(reverse("chillme:event-list-data"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(len(payload["items"]), 10)
        self.assertEqual(payload["pagination"], {
            "page": 1,
            "total_pages": 3,
            "total_count": 22,
            "has_previous": False,
            "has_next": True,
        })
        self.assertEqual(payload["query"], "")
        self.assertEqual(payload["items"][0]["owner_name"], "organizer")

    def test_event_list_counts_only_active_registrations(self):
        event = Event.objects.create(name="狀態統計活動", code="STATUS", owner=self.owner)
        for username, status in [
            ("active-list", Registration.Status.ACTIVE),
            ("pending-list", Registration.Status.PENDING),
            ("cancelled-list", Registration.Status.CANCELLED),
        ]:
            user = get_user_model().objects.create_user(username=username)
            Registration.objects.create(
                event=event, user=user, participant_name=username, status=status,
            )

        response = self.client.get(reverse("chillme:event-list-data"), {"q": "狀態統計"})

        self.assertEqual(response.json()["items"][0]["registration_count"], 1)

    def test_reuses_a_cached_response_for_the_same_normalized_request(self):
        data_url = reverse("chillme:event-list-data")

        with patch(
            "apps.chillme.views.Event.objects.select_related",
            wraps=Event.objects.select_related,
        ) as select_related:
            self.client.get(data_url, {"q": " 羽球 ", "page": 1})
            self.client.get(data_url, {"q": "羽球", "page": 1})

        self.assertEqual(select_related.call_count, 1)

    def test_returns_data_when_the_cache_read_fails(self):
        data_url = reverse("chillme:event-list-data")

        with patch("apps.chillme.views.cache", create=True) as mocked_cache:
            mocked_cache.get.side_effect = ConnectionError
            response = self.client.get(data_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["items"]), 10)
        mocked_cache.get.assert_called_once()

    def test_creating_an_event_advances_the_cache_version_after_commit(self):
        self.client.get(reverse("chillme:event-list-data"))
        initial_version = cache.get(EVENT_LIST_CACHE_VERSION_KEY)

        with self.captureOnCommitCallbacks(execute=True):
            Event.objects.create(
                name="快取後新增的活動",
                code="NEW-CACHE",
                owner=self.owner,
            )

        self.assertEqual(cache.get(EVENT_LIST_CACHE_VERSION_KEY), initial_version + 1)

    def test_rolled_back_event_creation_keeps_the_cache_version(self):
        self.client.get(reverse("chillme:event-list-data"))
        initial_version = cache.get(EVENT_LIST_CACHE_VERSION_KEY)

        with self.assertRaises(RuntimeError):
            with transaction.atomic():
                Event.objects.create(
                    name="取消建立的活動",
                    code="ROLLED-BACK",
                    owner=self.owner,
                )
                raise RuntimeError("rollback")

        self.assertEqual(cache.get(EVENT_LIST_CACHE_VERSION_KEY), initial_version)

    def test_event_creation_invalidates_cached_search_and_page_variants(self):
        data_url = reverse("chillme:event-list-data")
        self.client.get(data_url, {"page": 1})
        self.client.get(data_url, {"q": "新活動", "page": 1})
        self.client.get(data_url, {"page": 2})

        with self.captureOnCommitCallbacks(execute=True):
            Event.objects.create(
                name="新活動快取失效測試",
                code="INVALIDATE",
                owner=self.owner,
            )

        first_page = self.client.get(data_url, {"page": 1}).json()
        searched_page = self.client.get(data_url, {"q": "新活動", "page": 1}).json()
        second_page = self.client.get(data_url, {"page": 2}).json()

        self.assertEqual(first_page["pagination"]["total_count"], 23)
        self.assertEqual(second_page["pagination"]["total_count"], 23)
        self.assertEqual(
            [item["name"] for item in searched_page["items"]],
            ["新活動快取失效測試"],
        )

    def test_filters_and_preserves_query_on_requested_page(self):
        response = self.client.get(
            reverse("chillme:event-list-data"),
            {"q": " 羽球 ", "page": 2},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["query"], "羽球")
        self.assertEqual(payload["pagination"]["page"], 2)
        self.assertEqual(payload["pagination"]["total_count"], 21)
        self.assertEqual(len(payload["items"]), 10)
        self.assertEqual(payload["items"][0]["name"], "羽球活動 10")

    def test_normalizes_invalid_and_out_of_range_page_numbers(self):
        data_url = reverse("chillme:event-list-data")

        invalid_response = self.client.get(data_url, {"page": "zero"})
        out_of_range_response = self.client.get(data_url, {"page": 99})

        self.assertEqual(invalid_response.json()["pagination"]["page"], 1)
        self.assertEqual(out_of_range_response.json()["pagination"]["page"], 3)

    def test_returns_an_empty_page_for_a_query_without_matches(self):
        response = self.client.get(
            reverse("chillme:event-list-data"),
            {"q": "不存在"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"], [])
        self.assertEqual(response.json()["pagination"], {
            "page": 1,
            "total_pages": 1,
            "total_count": 0,
            "has_previous": False,
            "has_next": False,
        })

    def test_event_list_shell_exposes_the_data_endpoint(self):
        response = self.client.get(reverse("chillme:event-list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            reverse("chillme:event-list-data"),
        )
        self.assertContains(response, "event-list.js")


class EventParticipationTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="owner", password="test-password")
        self.member = get_user_model().objects.create_user(username="member", password="test-password")
        self.event = Event.objects.create(
            name="週末桌遊",
            code="TABLETOP",
            owner=self.owner,
            location="台北市",
            capacity=1,
        )

    @patch("apps.chillme.views.send_registration_confirmation.run")
    def test_authenticated_user_can_register_once_and_cancel(self, send_confirmation):
        self.client.force_login(self.member)
        register_url = reverse("chillme:event-register", kwargs={"event_id": self.event.id})

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(register_url)
        self.client.post(register_url)

        self.assertEqual(Registration.objects.filter(event=self.event, user=self.member).count(), 1)
        send_confirmation.assert_called_once_with(self.event.id, self.member.id)
        response = self.client.post(reverse("chillme:event-cancel-registration", kwargs={"event_id": self.event.id}))
        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        self.assertEqual(
            Registration.objects.get(event=self.event, user=self.member).status,
            Registration.Status.CANCELLED,
        )

    def test_cancelling_registration_retains_a_cancelled_record_and_releases_capacity(self):
        Registration.objects.create(event=self.event, user=self.member, participant_name="member")
        self.client.force_login(self.member)

        response = self.client.post(
            reverse("chillme:event-cancel-registration", kwargs={"event_id": self.event.id}),
        )

        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        registration = Registration.objects.get(event=self.event, user=self.member)
        self.assertEqual(registration.status, Registration.Status.CANCELLED)
        self.assertIsNotNone(registration.cancelled_at)
        self.client.logout()
        other_member = get_user_model().objects.create_user(username="other-member")
        self.client.force_login(other_member)
        response = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        self.assertContains(response, "我要報名")

    def test_event_detail_excludes_cancelled_registrations_from_active_count_and_list(self):
        Registration.objects.create(
            event=self.event,
            user=self.member,
            participant_name="已取消的會員",
            status=Registration.Status.CANCELLED,
            cancelled_at=timezone.now(),
        )
        Registration.objects.create(
            event=self.event,
            user=self.owner,
            participant_name="有效會員",
        )

        response = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))

        self.assertContains(response, "參加人數：1 / 1")
        self.assertContains(response, "有效會員")
        self.assertNotContains(response, "已取消的會員")

    def test_owner_can_confirm_attendance_only_after_event_starts(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=1)
        self.event.save(update_fields=["event_at"])
        registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("chillme:attendance-confirm", kwargs={
                "event_id": self.event.id, "registration_id": registration.id,
            }),
            {"status": Registration.Status.ATTENDED},
        )

        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        registration.refresh_from_db()
        self.assertEqual(registration.status, Registration.Status.ATTENDED)

    def test_attendance_confirmation_rejects_late_and_cancelled_registrations(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=8)
        self.event.save(update_fields=["event_at"])
        late_registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
        )
        self.client.force_login(self.owner)

        self.client.post(
            reverse("chillme:attendance-confirm", kwargs={
                "event_id": self.event.id, "registration_id": late_registration.id,
            }),
            {"status": Registration.Status.ATTENDED},
        )
        late_registration.refresh_from_db()
        self.assertEqual(late_registration.status, Registration.Status.ACTIVE)

        current_event = Event.objects.create(
            name="已取消報名活動", code="CANCELLED", owner=self.owner,
            event_at=timezone.now() - timezone.timedelta(days=1),
        )
        cancelled_registration = Registration.objects.create(
            event=current_event, user=self.member, participant_name="member",
            status=Registration.Status.CANCELLED, cancelled_at=timezone.now(),
        )
        response = self.client.post(
            reverse("chillme:attendance-confirm", kwargs={
                "event_id": current_event.id, "registration_id": cancelled_registration.id,
            }),
            {"status": Registration.Status.ATTENDED},
        )
        self.assertEqual(response.status_code, 404)
        cancelled_registration.refresh_from_db()
        self.assertEqual(cancelled_registration.status, Registration.Status.CANCELLED)

    def test_participant_cannot_confirm_attendance_or_evaluate_before_event_starts(self):
        self.event.event_at = timezone.now() + timezone.timedelta(hours=1)
        self.event.save(update_fields=["event_at"])
        registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
        )
        self.client.force_login(self.member)

        attendance = self.client.post(
            reverse("chillme:attendance-confirm", kwargs={
                "event_id": self.event.id, "registration_id": registration.id,
            }),
            {"status": Registration.Status.ATTENDED},
        )
        evaluation = self.client.post(
            reverse("chillme:activity-evaluation", kwargs={
                "event_id": self.event.id, "registration_id": registration.id,
            }),
            {"cooperation_smooth": "true"},
        )

        self.assertEqual(attendance.status_code, 404)
        self.assertRedirects(evaluation, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        registration.refresh_from_db()
        self.assertEqual(registration.status, Registration.Status.ACTIVE)
        self.assertFalse(ActivityEvaluation.objects.exists())

    def test_one_sided_evaluation_is_revealed_after_deadline(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=8)
        self.event.save(update_fields=["event_at"])
        registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.ATTENDED,
        )
        ActivityEvaluation.objects.create(
            registration=registration, evaluator=self.owner, reviewee=self.member,
            cooperation_smooth=False,
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))

        self.assertContains(response, "互評：待改善")

    def test_attended_participant_and_owner_can_each_submit_one_evaluation(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=1)
        self.event.save(update_fields=["event_at"])
        registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.ATTENDED,
        )
        url = reverse("chillme:activity-evaluation", kwargs={
            "event_id": self.event.id, "registration_id": registration.id,
        })
        self.client.force_login(self.owner)
        self.client.post(url, {"cooperation_smooth": "true"})
        self.client.post(url, {"cooperation_smooth": "false"})
        self.client.force_login(self.member)
        self.client.post(url, {
            "cooperation_smooth": "true", "event_occurred_as_arranged": "true",
        })

        self.assertEqual(ActivityEvaluation.objects.filter(registration=registration).count(), 2)
        self.assertTrue(ActivityEvaluation.objects.get(evaluator=self.owner).cooperation_smooth)
        self.assertTrue(ActivityEvaluation.objects.get(evaluator=self.member).event_occurred_as_arranged)

    def test_no_show_participant_cannot_evaluate_the_organizer(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=1)
        self.event.save(update_fields=["event_at"])
        registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.NO_SHOW,
        )
        self.client.force_login(self.member)

        self.client.post(
            reverse("chillme:activity-evaluation", kwargs={
                "event_id": self.event.id, "registration_id": registration.id,
            }),
            {"cooperation_smooth": "true", "event_occurred_as_arranged": "true"},
        )

        self.assertFalse(ActivityEvaluation.objects.filter(registration=registration).exists())

    def test_one_sided_evaluation_is_hidden_until_the_deadline(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=1)
        self.event.save(update_fields=["event_at"])
        registration = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.ATTENDED,
        )
        ActivityEvaluation.objects.create(
            registration=registration, evaluator=self.owner, reviewee=self.member,
            cooperation_smooth=False,
        )
        self.client.force_login(self.member)

        response = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))

        self.assertNotContains(response, "互評：待改善")

    def test_public_credit_summary_uses_confirmed_attendance_and_late_cancellations(self):
        now = timezone.now()
        for code, status, cancelled_at in [
            ("ATTEND", Registration.Status.ATTENDED, None),
            ("NOSHOW", Registration.Status.NO_SHOW, None),
            ("EARLY", Registration.Status.CANCELLED, now - timezone.timedelta(days=3)),
            ("LATE", Registration.Status.CANCELLED, now - timezone.timedelta(hours=2)),
        ]:
            event = Event.objects.create(
                name=code, code=code, owner=self.owner,
                event_at=now - timezone.timedelta(days=1),
            )
            Registration.objects.create(
                event=event, user=self.member, participant_name="member",
                status=status, cancelled_at=cancelled_at,
            )

        summary = public_credit_summary(self.member, now=now)

        self.assertEqual(summary["completed_participations"], 1)
        self.assertEqual(summary["attendance_rate"], 50)
        self.assertEqual(summary["recent_cancellation_rate"], 100)

    def test_public_credit_summary_excludes_timely_cancellation_and_includes_90_day_boundary(self):
        now = timezone.now()
        timely_event = Event.objects.create(
            name="準時取消", code="TIMELY", owner=self.owner,
            event_at=now - timezone.timedelta(days=1),
        )
        Registration.objects.create(
            event=timely_event, user=self.member, participant_name="member",
            status=Registration.Status.CANCELLED,
            cancelled_at=timely_event.event_at - timezone.timedelta(hours=24),
        )
        boundary_event = Event.objects.create(
            name="九十天邊界", code="D90BOUND", owner=self.owner,
            event_at=now - timezone.timedelta(days=90),
        )
        Registration.objects.create(
            event=boundary_event, user=self.member, participant_name="member",
            status=Registration.Status.CANCELLED,
            cancelled_at=boundary_event.event_at + timezone.timedelta(hours=1),
        )

        summary = public_credit_summary(self.member, now=now)

        self.assertEqual(summary["recent_cancellation_rate"], 100)

    def test_public_credit_summary_uses_insufficient_data_for_zero_denominators(self):
        summary = public_credit_summary(self.member, now=timezone.now())

        self.assertIsNone(summary["attendance_rate"])
        self.assertIsNone(summary["recent_cancellation_rate"])

    def test_full_event_does_not_accept_another_registration(self):
        Registration.objects.create(event=self.event, user=self.owner, participant_name="owner")
        self.client.force_login(self.member)

        self.client.post(reverse("chillme:event-register", kwargs={"event_id": self.event.id}))

        self.assertFalse(Registration.objects.filter(event=self.event, user=self.member).exists())

    def test_owner_can_approve_a_pending_registration(self):
        self.event.requires_approval = True
        self.event.save(update_fields=["requires_approval"])
        self.client.force_login(self.member)
        self.client.post(reverse("chillme:event-register", kwargs={"event_id": self.event.id}))
        registration = Registration.objects.get(event=self.event, user=self.member)
        self.assertEqual(registration.status, Registration.Status.PENDING)

        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("chillme:registration-approval", kwargs={
                "event_id": self.event.id, "registration_id": registration.id,
            }),
            {"decision": "approve"},
        )

        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        registration.refresh_from_db()
        self.assertEqual(registration.status, Registration.Status.ACTIVE)

    def test_cancelled_user_can_reapply_and_becomes_pending_when_approval_is_required(self):
        self.event.requires_approval = True
        self.event.save(update_fields=["requires_approval"])
        Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.CANCELLED, cancelled_at=timezone.now(),
        )
        self.client.force_login(self.member)

        response = self.client.post(reverse("chillme:event-register", kwargs={"event_id": self.event.id}))

        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        registration = Registration.objects.get(event=self.event, user=self.member)
        self.assertEqual(registration.status, Registration.Status.PENDING)
        self.assertIsNone(registration.cancelled_at)

    def test_pending_registration_can_be_cancelled(self):
        self.event.requires_approval = True
        self.event.save(update_fields=["requires_approval"])
        self.client.force_login(self.member)
        self.client.post(reverse("chillme:event-register", kwargs={"event_id": self.event.id}))

        response = self.client.post(
            reverse("chillme:event-cancel-registration", kwargs={"event_id": self.event.id}),
        )

        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        self.assertEqual(
            Registration.objects.get(event=self.event, user=self.member).status,
            Registration.Status.CANCELLED,
        )

    def test_full_event_keeps_a_pending_registration_pending_when_approval_is_attempted(self):
        Registration.objects.create(event=self.event, user=self.owner, participant_name="owner")
        pending = Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.PENDING,
        )
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("chillme:registration-approval", kwargs={
                "event_id": self.event.id, "registration_id": pending.id,
            }),
            {"decision": "approve"},
            follow=True,
        )

        pending.refresh_from_db()
        self.assertEqual(pending.status, Registration.Status.PENDING)
        self.assertContains(response, "活動已額滿，無法再同意報名。")

    def test_pending_registration_does_not_show_attendance_or_evaluation_controls(self):
        self.event.event_at = timezone.now() - timezone.timedelta(days=1)
        self.event.save(update_fields=["event_at"])
        Registration.objects.create(
            event=self.event, user=self.member, participant_name="member",
            status=Registration.Status.PENDING,
        )
        self.client.force_login(self.owner)

        response = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))

        self.assertNotContains(response, "確認出席")
        self.assertNotContains(response, "合作順暢")

    @patch("apps.chillme.views.send_registration_pending_email.run", side_effect=RuntimeError("mail unavailable"))
    def test_registration_shows_a_warning_when_pending_notification_fails(self, _send_pending):
        self.event.requires_approval = True
        self.event.save(update_fields=["requires_approval"])
        self.client.force_login(self.member)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse("chillme:event-register", kwargs={"event_id": self.event.id}),
                follow=True,
            )

        self.assertContains(response, "通知信寄送失敗")

    def test_dashboard_shows_owned_and_registered_events(self):
        joined_event = Event.objects.create(name="電影", code="MOVIE", owner=self.member)
        Registration.objects.create(event=joined_event, user=self.owner, participant_name="owner")
        self.client.force_login(self.owner)

        response = self.client.get(reverse("chillme:dashboard"))

        self.assertContains(response, self.event.name)
        self.assertContains(response, joined_event.name)

    def test_dashboard_renders_calendar_for_current_user_events(self):
        self.event.event_at = timezone.make_aware(datetime(2026, 12, 20, 14, 30))
        self.event.save(update_fields=["event_at"])
        joined_event = Event.objects.create(
            name="電影", code="MOVIE-CALENDAR", owner=self.member,
            event_at=timezone.make_aware(datetime(2026, 12, 21, 19, 0)),
        )
        other_event = Event.objects.create(
            name="別人的活動", code="OTHER-CALENDAR", owner=self.member,
            event_at=timezone.make_aware(datetime(2026, 12, 22, 19, 0)),
        )
        no_time_event = Event.objects.create(name="時間待定", code="NO-TIME-DASH", owner=self.owner)
        Registration.objects.create(event=self.event, user=self.owner, participant_name="owner")
        Registration.objects.create(event=joined_event, user=self.owner, participant_name="owner")
        self.client.force_login(self.owner)

        response = self.client.get(reverse("chillme:dashboard"), {"year": 2026, "month": 12})
        self.assertContains(response, "我的行事曆")
        self.assertContains(response, self.event.name)
        self.assertContains(response, joined_event.name)
        self.assertNotContains(response, other_event.name)

    def test_dashboard_counts_only_active_registrations_for_owned_events(self):
        active_user = get_user_model().objects.create_user(username="active-dashboard")
        pending_user = get_user_model().objects.create_user(username="pending-dashboard")
        cancelled_user = get_user_model().objects.create_user(username="cancelled-dashboard")
        Registration.objects.create(event=self.event, user=active_user, participant_name="active")
        Registration.objects.create(
            event=self.event, user=pending_user, participant_name="pending",
            status=Registration.Status.PENDING,
        )
        Registration.objects.create(
            event=self.event, user=cancelled_user, participant_name="cancelled",
            status=Registration.Status.CANCELLED, cancelled_at=timezone.now(),
        )
        self.client.force_login(self.owner)

        response = self.client.get(reverse("chillme:dashboard"))

        self.assertContains(response, "1 / 1 人已報名")

    def test_dashboard_requires_login_and_navigates_months(self):
        self.client.force_login(self.owner)
        december = self.client.get(reverse("chillme:dashboard"), {"year": 2026, "month": 12})
        self.assertContains(december, "?year=2027&month=1")

        self.client.logout()
        anonymous = self.client.get(reverse("chillme:dashboard"))
        self.assertEqual(anonymous.status_code, 302)
        self.assertIn(reverse("account_login"), anonymous["Location"])

    def test_user_can_create_edit_and_delete_a_personal_schedule_entry(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("chillme:personal-entry-create"), {"title": "看牙醫", "scheduled_at": "2026-12-20T09:30", "note": "帶健保卡"})
        entry = PersonalScheduleEntry.objects.get(owner=self.owner, title="看牙醫")
        dashboard = self.client.get(reverse("chillme:dashboard"), {"year": 2026, "month": 12})
        self.assertContains(dashboard, "看牙醫")
        self.assertContains(dashboard, 'value="2026-12-20T09:30"')
        self.client.post(reverse("chillme:personal-entry-edit", kwargs={"entry_id": entry.id}), {"title": "回診", "scheduled_at": "2026-12-20T10:00", "note": "改時間"})
        entry.refresh_from_db()
        self.assertEqual((entry.title, entry.note), ("回診", "改時間"))
        self.client.post(reverse("chillme:personal-entry-delete", kwargs={"entry_id": entry.id}))
        self.assertFalse(PersonalScheduleEntry.objects.filter(id=entry.id).exists())

    def test_user_cannot_change_another_users_personal_schedule_entry(self):
        entry = PersonalScheduleEntry.objects.create(owner=self.member, title="別人的安排", scheduled_at=timezone.make_aware(datetime(2026, 12, 20, 9, 30)))
        self.client.force_login(self.owner)
        response = self.client.post(reverse("chillme:personal-entry-edit", kwargs={"entry_id": entry.id}), {"title": "被修改", "scheduled_at": "2026-12-20T10:00"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.client.post(reverse("chillme:personal-entry-delete", kwargs={"entry_id": entry.id})).status_code, 404)
        entry.refresh_from_db()
        self.assertEqual(entry.title, "別人的安排")

    def test_create_event_accepts_schedule_location_and_capacity(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("chillme:event-create"),
            {"name": "晨跑", "code": "RUN2026", "event_at": "2026-12-01T08:30", "location": "河濱公園", "region_type": "taiwan", "region_city": "台北市", "region_district": "大安區", "capacity": "6", "description": "一起輕鬆跑"},
        )

        event = Event.objects.get(code="RUN2026")
        self.assertRedirects(response, reverse("chillme:event-detail", kwargs={"event_id": event.id}))
        self.assertEqual(event.location, "河濱公園")
        self.assertEqual(event.capacity, 6)

    def test_public_calendar_and_external_calendar_actions_are_removed(self):
        self.assertEqual(self.client.get("/chillme/calendar/").status_code, 404)
        self.assertEqual(self.client.get(f"/chillme/events/{self.event.id}/calendar.ics").status_code, 404)

        response = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        self.assertNotContains(response, "加入 Google Calendar")
        self.assertNotContains(response, "下載 .ics 檔")

    @patch("apps.chillme.tasks.EmailMultiAlternatives")
    @override_settings(
        RESEND_API_KEY="re_test",
        RESEND_FROM_EMAIL="揪命啊 <noreply@example.com>",
    )
    def test_registration_confirmation_sends_email_to_the_registered_user(self, email_message):
        self.member.email = "member@example.com"
        self.member.save(update_fields=["email"])
        email_message.return_value.send.return_value = 1
        result = send_registration_confirmation.run(self.event.id, self.member.id)

        self.assertEqual(result["status"], "sent")
        self.assertEqual(result["sent_count"], 1)
        self.assertEqual(email_message.call_args.kwargs["to"], ["member@example.com"])
        self.assertEqual(email_message.return_value.attach_alternative.call_args.args[1], "text/html")


@override_settings(
    STORAGES={
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    },
)
class ClubCommunityTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.leader = user_model.objects.create_user(username="club-leader", password="test-password")
        self.applicant = user_model.objects.create_user(username="club-applicant", password="test-password")
        self.outsider = user_model.objects.create_user(username="club-outsider", password="test-password")
        self.club = Club.objects.create(name="測試俱樂部", leader=self.leader)
        ClubMembership.objects.create(
            club=self.club, user=self.leader, status=ClubMembership.Status.ACTIVE,
        )
        self.event = Event.objects.create(
            name="俱樂部限定活動", code="CLUB-ONLY", owner=self.leader,
            club=self.club, location="測試地點", capacity=8,
        )

    def test_non_member_cannot_open_or_register_for_club_event(self):
        self.client.force_login(self.outsider)

        detail = self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id}))
        registration = self.client.post(reverse("chillme:event-register", kwargs={"event_id": self.event.id}))

        self.assertEqual(detail.status_code, 404)
        self.assertRedirects(registration, reverse("chillme:event-list"))
        self.assertFalse(Registration.objects.filter(event=self.event, user=self.outsider).exists())

    def test_leader_approval_activates_join_request_and_member_can_open_event(self):
        membership = ClubMembership.objects.create(
            club=self.club, user=self.applicant, status=ClubMembership.Status.PENDING,
        )
        self.client.force_login(self.leader)
        response = self.client.post(
            reverse("chillme:club-membership-approval", kwargs={
                "club_id": self.club.id, "membership_id": membership.id,
            }),
            {"decision": "approve"},
        )
        self.assertRedirects(response, reverse("chillme:club-detail", kwargs={"club_id": self.club.id}))
        membership.refresh_from_db()
        self.assertEqual(membership.status, ClubMembership.Status.ACTIVE)

        self.client.force_login(self.applicant)
        self.assertEqual(
            self.client.get(reverse("chillme:event-detail", kwargs={"event_id": self.event.id})).status_code,
            200,
        )

    def test_profile_shows_active_club_and_saved_award(self):
        ClubMembership.objects.create(
            club=self.club, user=self.applicant, status=ClubMembership.Status.ACTIVE,
        )
        ClubMonthlyAward.objects.create(
            club=self.club, user=self.applicant, month=timezone.localdate().replace(day=1), rank=1, points=28,
        )
        self.client.force_login(self.applicant)

        response = self.client.get(reverse("chillme:my-profile"))

        self.assertContains(response, self.club.name)
        self.assertContains(response, "金牌")

    def test_empty_club_leaderboard_does_not_show_demo_members(self):
        self.client.force_login(self.leader)

        response = self.client.get(reverse("chillme:club-detail", kwargs={"club_id": self.club.id}))

        self.assertContains(response, "本月尚無排行紀錄")
        self.assertNotContains(response, "小安")

    @patch("django.utils.timezone.localdate", return_value=datetime(2026, 12, 15).date())
    def test_monthly_awards_keep_first_three_person_snapshot_when_task_retries(self, _localdate):
        users = [self.applicant]
        users.extend(
            get_user_model().objects.create_user(username=f"contributor-{index}")
            for index in range(2, 5)
        )
        november = timezone.make_aware(datetime(2026, 11, 20, 12, 0))
        for index, user in enumerate(users, 1):
            post = ClubPost.objects.create(
                club=self.club, author=user, title=f"貢獻 {index}", content="測試",
            )
            ClubPost.objects.filter(id=post.id).update(created_at=november)

        self.assertEqual(finalize_club_monthly_awards.run(), 3)
        first_snapshot = list(
            ClubMonthlyAward.objects.filter(club=self.club, month=datetime(2026, 11, 1).date())
            .order_by("rank").values_list("user_id", "rank", "points")
        )

        extra = ClubPost.objects.create(
            club=self.club, author=users[3], title="重跑後的新貢獻", content="測試",
        )
        ClubPost.objects.filter(id=extra.id).update(created_at=november)

        self.assertEqual(finalize_club_monthly_awards.run(), 0)
        self.assertEqual(
            ClubMonthlyAward.objects.filter(club=self.club, month=datetime(2026, 11, 1).date()).count(),
            3,
        )
        self.assertEqual(
            list(ClubMonthlyAward.objects.filter(club=self.club, month=datetime(2026, 11, 1).date())
                 .order_by("rank").values_list("user_id", "rank", "points")),
            first_snapshot,
        )
