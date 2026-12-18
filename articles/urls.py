"""URL patterns for the web pages and the REST API."""

from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from . import api_views
from .views import (
    register,
    home,
    article_create,
    article_detail,
    my_articles,
    article_update,
    article_delete,
    approval_queue,
    article_approve,
    subscribe_page,
    toggle_subscription,
    newsletter_list,
    newsletter_create,
    newsletter_detail,
    newsletter_update,
    newsletter_delete,
)

urlpatterns = [
    path("register/", register, name="register"),
    path("", home, name="home"),
    path("articles/new/", article_create, name="article_create"),
    path("articles/<int:pk>/", article_detail, name="article_detail"),
    path("my-articles/", my_articles, name="my_articles"),
    path("articles/<int:pk>/edit/", article_update, name="article_update"),
    path("articles/<int:pk>/delete/", article_delete, name="article_delete"),
    path("approve/", approval_queue, name="approval_queue"),
    path(
        "articles/<int:pk>/approve/", article_approve, name="article_approve"
    ),
    path("api/approved/", api_views.approved_log, name="api_approved"),
    path("subscribe/", subscribe_page, name="subscribe"),
    path(
        "subscribe/<str:kind>/<int:pk>/",
        toggle_subscription,
        name="toggle_subscription",
    ),
    path("newsletters/", newsletter_list, name="newsletter_list"),
    path("newsletters/new/", newsletter_create, name="newsletter_create"),
    path("newsletters/<int:pk>/", newsletter_detail, name="newsletter_detail"),
    path(
        "newsletters/<int:pk>/edit/",
        newsletter_update,
        name="newsletter_update",
    ),
    path(
        "newsletters/<int:pk>/delete/",
        newsletter_delete,
        name="newsletter_delete",
    ),
    path("api/token/", obtain_auth_token, name="api_token"),
    path("api/articles/", api_views.article_list, name="api_article_list"),
    path(
        "api/articles/subscribed/",
        api_views.subscribed_articles,
        name="api_subscribed",
    ),
    path(
        "api/articles/<int:pk>/",
        api_views.article_detail,
        name="api_article_detail",
    ),
    path(
        "api/articles/<int:pk>/approve/",
        api_views.article_approve_api,
        name="api_article_approve",
    ),
    path(
        "api/newsletters/",
        api_views.newsletter_list_api,
        name="api_newsletter_list",
    ),
]
