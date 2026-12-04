
from django.urls import path

from .views import (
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
)

app_name = "chillme"

urlpatterns = [
    path("events/", EventListView.as_view(), name="event-list"),
    path("events/data/", EventListDataView.as_view(), name="event-list-data"),
    path("events/create/", EventCreateView.as_view(), name="event-create"),
    path("events/<int:event_id>/", EventDetailView.as_view(), name="event-detail"),
    path("events/<int:event_id>/register/", EventRegistrationView.as_view(), name="event-register"),
    path("events/<int:event_id>/cancel-registration/", EventRegistrationCancelView.as_view(), name="event-cancel-registration"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("dashboard/personal-entries/create/", PersonalScheduleEntryCreateView.as_view(), name="personal-entry-create"),
    path("dashboard/personal-entries/<int:entry_id>/edit/", PersonalScheduleEntryEditView.as_view(), name="personal-entry-edit"),
    path("dashboard/personal-entries/<int:entry_id>/delete/", PersonalScheduleEntryDeleteView.as_view(), name="personal-entry-delete"),
]
