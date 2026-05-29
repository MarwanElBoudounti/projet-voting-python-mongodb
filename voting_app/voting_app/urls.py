from django.contrib import admin
from django.urls import path
from core import views

urlpatterns = [

    # ================= HOME =================
    path("", views.home, name="home"),

    # ================= AUTH =================
    path("register/", views.register, name="register"),
    path("login/", views.login, name="login"),
    path("logout/", views.logout, name="logout"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("reset-password/", views.reset_password, name="reset_password"),

    # ================= DASHBOARD =================
    path("dashboard/", views.dashboard, name="dashboard"),

    # ================= (LISTE PUBLIQUE) =================
    path("polls/", views.list_polls, name="list_polls"),

    # ================= (DETAIL + VOTE) =================
    path("poll/<str:poll_id>/", views.poll_detail, name="poll_detail"),

    # ================= SUCCESS =================
    path("poll/<str:poll_id>/success/", views.vote_success, name="vote_success"),

    # ================= RESULTS =================
    path("poll/<str:poll_id>/results/", views.results, name="poll_results"),

    # ================= ADMIN =================
    path("admin/polls/", views.admin_polls, name="admin_polls"),
    path("admin/poll/create/", views.admin_create_poll, name="admin_create_poll"),
    path("admin/poll/<str:poll_id>/edit/", views.admin_edit_poll, name="admin_edit_poll"),
    path("admin/poll/<str:poll_id>/delete/", views.admin_delete_poll, name="admin_delete_poll"),
    path("admin/poll/<str:poll_id>/toggle/", views.admin_toggle_poll, name="admin_toggle_poll"),

    # ================= EXTRA =================
    path("my-votes/", views.my_votes, name="my_votes"),
    path("my-votes/", views.my_votes, name="my_votes"), 
# ADMIN
path("admin/polls/", views.admin_polls),

path("admin/poll/create/", views.admin_create_poll),
path("admin/poll/<str:poll_id>/edit/", views.admin_edit_poll),
path("admin/poll/<str:poll_id>/add-option/", views.admin_add_option),

path("admin/poll/<str:poll_id>/delete/", views.admin_delete_poll),
path("admin/poll/<str:poll_id>/toggle/", views.admin_toggle_poll),

path("admin/poll/<str:poll_id>/stats/", views.admin_poll_stats),

]
