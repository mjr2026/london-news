"""REST API views for the news site.

It lists, creates, reads, updates, deletes and approves articles, lists
newsletters and logs approvals. Clients authenticate with a token from
/api/token/.
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .models import Article, Newsletter
from .serializers import ArticleSerializer, NewsletterSerializer
from .views import can_manage, email_subscribers, post_to_api


@api_view(["POST"])
@permission_classes([AllowAny])
def approved_log(request):
    """Receive and log an approved article (simulates an external service)."""
    print(f"[API] Approved article logged: {request.data}")
    return Response({"logged": request.data}, status=201)


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def article_list(request):
    """GET: all approved articles. POST: a journalist creates one."""
    if request.method == "GET":
        articles = Article.objects.filter(approved=True).order_by(
            "-created_at"
        )
        serializer = ArticleSerializer(articles, many=True)
        return Response(serializer.data)

    if request.user.role != "journalist":
        return Response(
            {"detail": "Only journalists can create articles."}, status=403
        )
    serializer = ArticleSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(author=request.user)
        return Response(serializer.data, status=201)
    return Response(serializer.errors, status=400)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def subscribed_articles(request):
    """Return approved articles from the reader's subscriptions.

    :param request: The API request, sent with the reader's token.
    :type request: rest_framework.request.Request
    :returns: A JSON list of approved articles written by journalists the
        reader follows, or published by publishers they follow. Each article
        appears once.
    :rtype: rest_framework.response.Response
    """

    user = request.user
    articles = (
        Article.objects.filter(approved=True)
        .filter(
            Q(author__in=user.subscribed_journalists.all())
            | Q(publisher__in=user.subscribed_publishers.all())
        )
        .distinct()
        .order_by("-created_at")
    )
    serializer = ArticleSerializer(articles, many=True)
    return Response(serializer.data)


@api_view(["GET", "PUT", "DELETE"])
@permission_classes([IsAuthenticated])
def article_detail(request, pk):
    """Read, update or delete one article."""
    article = get_object_or_404(Article, pk=pk)

    if request.method == "GET":
        if not article.approved and not can_manage(request.user, article):
            return Response({"detail": "Not found."}, status=404)
        return Response(ArticleSerializer(article).data)

    if not can_manage(request.user, article):
        return Response({"detail": "Not allowed"}, status=403)

    if request.method == "PUT":
        serializer = ArticleSerializer(
            article, data=request.data, partial=True
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)

    article.delete()
    return Response(status=204)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def article_approve_api(request, pk):
    """Editor approves an article: email subscribers and log it."""
    if request.user.role != "editor":
        return Response({"detail": "Only editors can approve."}, status=403)
    article = get_object_or_404(Article, pk=pk, approved=False)
    article.approved = True
    article.save()
    email_subscribers(article)
    post_to_api(article, request)
    return Response(ArticleSerializer(article).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def newsletter_list_api(request):
    """List all newsletters."""
    newsletters = Newsletter.objects.order_by("-created_at")
    return Response(NewsletterSerializer(newsletters, many=True).data)
