from django.urls import path

from .views import HomeView,TextResponseView,JsonResponseView,GoHomeView,GreetingView,toggle_interest,save_interests

app_name = "core"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("text/", TextResponseView.as_view(), name="text"),
    path("json/", JsonResponseView.as_view(), name="json"),
    path("go-home/", GoHomeView.as_view(), name="go-home"),
    path("greeting/", GreetingView.as_view(), name="greeting"),
    path("interests/<int:tag_id>/toggle/", toggle_interest, name="toggle-interest"),
    path("interests/save/", save_interests, name="save-interests"),
    path("greeting/", GreetingView.as_view(), name="greeting"),

]
