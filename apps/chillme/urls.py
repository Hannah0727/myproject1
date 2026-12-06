
from django.urls import path

from .views import (
    ActivityCreditView,
    ActivityEvaluationCreateView,
    AttendanceConfirmView,
    RegistrationApprovalView,
    DashboardView,
    EventCreateView,
    EventDetailView,
    EventListDataView,
    EventListView,
    EventRegistrationCancelView,
    EventRegistrationView,
    PersonalScheduleEntryCreateView,
    PersonalScheduleEntryEditView,
    PersonalScheduleEntryDeleteView,
    MyProfileView,
)

app_name = "chillme"

urlpatterns = [
    path("events/", EventListView.as_view(), name="event-list"),
    path("events/data/", EventListDataView.as_view(), name="event-list-data"),
    path("events/create/", EventCreateView.as_view(), name="event-create"),
    path("events/<int:event_id>/", EventDetailView.as_view(), name="event-detail"),
    path("events/<int:event_id>/register/", EventRegistrationView.as_view(), name="event-register"),
    path("events/<int:event_id>/cancel-registration/", EventRegistrationCancelView.as_view(), name="event-cancel-registration"),
    path("events/<int:event_id>/registrations/<int:registration_id>/approval/", RegistrationApprovalView.as_view(), name="registration-approval"),
    path("events/<int:event_id>/registrations/<int:registration_id>/attendance/", AttendanceConfirmView.as_view(), name="attendance-confirm"),
    path("events/<int:event_id>/registrations/<int:registration_id>/evaluation/", ActivityEvaluationCreateView.as_view(), name="activity-evaluation"),
    path("users/<int:user_id>/credit/", ActivityCreditView.as_view(), name="activity-credit"),
    path("profile/", MyProfileView.as_view(), name="my-profile"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("dashboard/personal-entries/create/", PersonalScheduleEntryCreateView.as_view(), name="personal-entry-create"),
    path("dashboard/personal-entries/<int:entry_id>/edit/", PersonalScheduleEntryEditView.as_view(), name="personal-entry-edit"),
    path("dashboard/personal-entries/<int:entry_id>/delete/", PersonalScheduleEntryDeleteView.as_view(), name="personal-entry-delete"),
]
