from django.views.generic import TemplateView
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.views import View

from apps.chillme.models import Event, Tag
from apps.accounts.models import UserProfile

class HomeView(TemplateView):
    template_name = "core/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        events = Event.objects.select_related("owner").prefetch_related("registrations")
        common_names = (
            "運動", "美食", "咖啡甜點", "桌遊", "電玩", "電影娛樂", "音樂",
            "旅遊", "攝影", "展覽", "讀書會", "語言交流", "程式交流",
            "戶外活動", "登山", "跑步", "羽球", "健身", "寵物",
        )
        common_tags = [
            Tag.objects.get_or_create(name=name)[0]
            for name in common_names
        ]
        context["interest_tags"] = common_tags
        if self.request.user.is_authenticated:
            profile = UserProfile.objects.get_or_create(user=self.request.user)[0]
            selected = [tag for tag in common_tags if profile.interests.filter(id=tag.id).exists()]
            fallback = [tag for tag in common_tags if tag.id not in {selected_tag.id for selected_tag in selected}]
            context["home_tags"] = (selected + fallback)[:6]
            context["interest_ids"] = {tag.id for tag in selected}
        else:
            context["home_tags"] = common_tags[:6]
            context["interest_ids"] = set()
        context["new_events"] = events[:3]
        context["upcoming_events"] = events.filter(event_at__isnull=False).order_by("event_at")[:3]
        return context


@login_required
def toggle_interest(request, tag_id):
    if request.method != "POST":
        return redirect("core:home")
    profile = UserProfile.objects.get_or_create(user=request.user)[0]
    tag = get_object_or_404(Tag, id=tag_id)
    if profile.interests.filter(id=tag.id).exists():
        profile.interests.remove(tag)
    elif profile.interests.count() < 6:
        profile.interests.add(tag)
    return redirect("core:home")


@login_required
def save_interests(request):
    if request.method == "POST":
        profile = UserProfile.objects.get_or_create(user=request.user)[0]
        ids = request.POST.getlist("tags")[:6]
        profile.interests.set(Tag.objects.filter(id__in=ids))
    return redirect("core:home")
class TextResponseView(View):
    def get(self, request):
        return HttpResponse("這是一段由 HttpResponse 回傳的文字。")

class JsonResponseView(View):
    def get(self, request):
        return JsonResponse(
            {
                "message": "這是一份由 JsonResponse 回傳的資料。",
                "course": "Python 全端開發",
            },
            status=200,
        )


from django.shortcuts import redirect

class GoHomeView(View):
    def get(self, request):
        return redirect("core:home")

class GreetingView(View):
    def get(self, request):
        name = request.GET.get("name", "訪客")
        context = {"name": name}
        return render(request, "core/greeting.html", context)
