
from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("signup/", views.guardian_signup, name="signup"),
    path(
           "dashboard/",
           views.guardian_dashboard,
           name="dashboard",
    ),
    path(
        "activate/<str:token>/",
        views.activate_guardian,
        name="activate",
    ),
    path(
        "login/",
        views.RoleBasedLoginView.as_view(
            template_name="accounts/login.html",
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),
    path(
    "children/register/",
    views.register_child,
    name="register_child",
),
   
]
