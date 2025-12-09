from django.urls import path
from . import views

app_name = "notes"

urlpatterns = [
    path("", views.landing_view, name="landing"),
    path("signup/", views.signup_view, name="signup"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("home/", views.home_view, name="home"),

    path("notes/new/", views.create_note_view, name="create_note"),
    path("notes/<int:note_id>/", views.note_view, name="note_view"),
    path("notes/<int:note_id>/recycle/", views.recycle_note_view, name="recycle_note"),
    path("notes/<int:note_id>/delete/", views.delete_note_view, name="delete_note"),

    path("tags/create/", views.create_tag_view, name="create_tag"),
    path("tags/<int:tag_id>/", views.tag_view, name="tag_view"),
    path("tags/<int:tag_id>/delete/", views.delete_tag_view, name="delete_tag"),

    path("recycle-bin/", views.recycle_bin_view, name="recycle_bin"),

    path("profile/", views.profile_view, name="profile"),
    path("profile/change-password/", views.change_password_view, name="change_password"),
    path("profile/delete/", views.delete_profile_view, name="delete_profile"),

]
