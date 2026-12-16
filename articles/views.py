"""Web views for the news site.

Covers articles, newsletters, subscriptions, approval and registration.
"""

from django.contrib.auth.models import Group
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.core.mail import send_mail
import requests


from .forms import RegistrationForm, ArticleForm, NewsletterForm
from .models import Article, Publisher, User, Newsletter


def can_manage(user, item):
    """Check whether a user may edit or delete an article or newsletter.

    Editors can manage anything; journalists only their own items.

    :param user: The logged-in user trying to edit or delete an item.
    :type user: User
    :param item: The article or newsletter being managed. Named "item" because
        it can be either.
    :type item: Article or Newsletter
    :returns: True if the user is an editor, or journalist trying to edit or
        delete their own article or newsletter; otherwise False.
    :rtype: bool
    """
    if user.role == "editor":
        return True
    return user.role == "journalist" and item.author == user


def get_subscriber_emails(article):
    """Collect emails subscribed to the article's journalist or publisher.

    :param article: The approved article to be sent to the subscriber list.
    :type article: Article
    :returns: A list of emails of readers following the article's journalist or
        its publisher. Empty if no one has subscribed.
    :rtype: list
    """
    emails = set(article.author.followers.values_list("email", flat=True))
    if article.publisher:
        emails.update(
            article.publisher.subscribers.values_list("email", flat=True)
        )
    emails.discard("")
    return list(emails)


def post_to_api(article, request):
    """Log the approved article at our own /api/approved endpoint."""
    url = request.build_absolute_uri("/api/approved/")
    data = {
        "id": article.pk,
        "title": article.title,
        "author": article.author.username,
    }
    try:
        response = requests.post(url, json=data, timeout=5)
        response.raise_for_status()
        return True
    except requests.RequestException:
        return False


@login_required
def article_approve(request, pk):
    """Editor approves an article, then emails subscribers and logs it."""
    if request.user.role != "editor" or request.method != "POST":
        raise Http404
    article = get_object_or_404(Article, pk=pk, approved=False)
    article.approved = True
    article.save()
    email_subscribers(article)
    post_to_api(article, request)
    return redirect("approval_queue")


def email_subscribers(article):
    """Email an approved article to its subscribers. Returns True if sent.

    :param article: The approved article to be sent.
    :type article: Article
    :returns: True if the email was sent; False if there are no recipients
        or sending failed. Errors are caught, so approval still succeeds if
        email fails.
    :rtype: bool
    """
    recipients = get_subscriber_emails(article)
    if not recipients:
        return False
    try:
        send_mail(
            subject=f"New article: {article.title}",
            message=article.content,
            from_email="news@londonnew.london",
            recipient_list=recipients,
        )
        return True
    except Exception:
        return False


@login_required
@permission_required("articles.change_article", raise_exception=True)
def article_update(request, pk):
    """Edit an article (author or editor)."""
    article = get_object_or_404(Article, pk=pk)
    if not can_manage(request.user, article):
        raise Http404
    if request.method == "POST":
        form = ArticleForm(request.POST, instance=article)
        if form.is_valid():
            form.save()
            return redirect("article_detail", pk=article.pk)
    else:
        form = ArticleForm(instance=article)
    return render(request, "articles/article_form.html", {"form": form})


@login_required
@permission_required("articles.delete_article", raise_exception=True)
def article_delete(request, pk):
    """Delete an article after confirmation (author or editor)."""
    article = get_object_or_404(Article, pk=pk)
    if not can_manage(request.user, article):
        raise Http404
    if request.method == "POST":
        article.delete()
        return redirect("home")
    return render(
        request, "articles/article_confirm_delete.html", {"article": article}
    )


def register(request):
    """Create an account and add the user to the group for their role."""
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            group = Group.objects.get(name=user.role.capitalize())
            user.groups.add(group)
            if user.role != "reader":
                user.subscribed_publishers.clear()
                user.subscribed_journalists.clear()
            return redirect("login")
    else:
        form = RegistrationForm()
    return render(request, "articles/register.html", {"form": form})


def home(request):
    """List all approved articles, newest first."""
    articles = Article.objects.filter(approved=True).order_by("-created_at")
    return render(request, "articles/home.html", {"articles": articles})


@login_required
@permission_required("articles.add_article", raise_exception=True)
def article_create(request):
    """Let a journalist write a new article (starts unapproved)."""
    if request.method == "POST":
        form = ArticleForm(request.POST)
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.save()
            return redirect("home")
    else:
        form = ArticleForm()
    return render(request, "articles/article_form.html", {"form": form})


def article_detail(request, pk):
    """Show one article. Unapproved ones: author and editors only."""
    article = get_object_or_404(Article, pk=pk)
    if not article.approved:
        is_author = article.author == request.user
        is_editor = (
            request.user.is_authenticated and request.user.role == "editor"
        )
        if not (is_author or is_editor):
            raise Http404
    context = {
        "article": article,
        "can_manage": (
            request.user.is_authenticated and can_manage(request.user, article)
        ),
    }
    return render(request, "articles/article_detail.html", context)


@login_required
@permission_required("articles.add_article", raise_exception=True)
def my_articles(request):
    """List the logged-in journalist's own articles."""
    articles = Article.objects.filter(author=request.user).order_by(
        "-created_at"
    )
    return render(request, "articles/my_articles.html", {"articles": articles})


@login_required
@permission_required("articles.change_article", raise_exception=True)
def approval_queue(request):
    """List unapproved articles for editors."""
    if request.user.role != "editor":
        raise Http404
    articles = Article.objects.filter(approved=False).order_by("created_at")
    return render(
        request, "articles/approval_queue.html", {"articles": articles}
    )


@login_required
def subscribe_page(request):
    """Show publishers and journalists a reader can follow."""
    if request.user.role != "reader":
        raise Http404
    context = {
        "publishers": Publisher.objects.all(),
        "journalists": User.objects.filter(role="journalist"),
        "my_publishers": request.user.subscribed_publishers.all(),
        "my_journalists": request.user.subscribed_journalists.all(),
    }
    return render(request, "articles/subscribe.html", context)


@login_required
def toggle_subscription(request, kind, pk):
    """Follow or unfollow a publisher or journalist."""
    if request.user.role != "reader" or request.method != "POST":
        raise Http404
    if kind == "publisher":
        target = get_object_or_404(Publisher, pk=pk)
        subscriptions = request.user.subscribed_publishers
    elif kind == "journalist":
        target = get_object_or_404(User, pk=pk, role="journalist")
        subscriptions = request.user.subscribed_journalists
    else:
        raise Http404

    if subscriptions.filter(pk=target.pk).exists():
        subscriptions.remove(target)
    else:
        subscriptions.add(target)
    return redirect("subscribe")


@login_required
@permission_required("articles.add_newsletter", raise_exception=True)
def newsletter_create(request):
    """Journalists and editors create a newsletter."""
    if request.method == "POST":
        form = NewsletterForm(request.POST)
        if form.is_valid():
            newsletter = form.save(commit=False)
            newsletter.author = request.user
            newsletter.save()
            form.save_m2m()
            return redirect("newsletter_detail", pk=newsletter.pk)
    else:
        form = NewsletterForm()
    return render(request, "articles/newsletter_form.html", {"form": form})


def newsletter_list(request):
    """List all newsletters, newest first."""
    newsletters = Newsletter.objects.order_by("-created_at")
    return render(
        request, "articles/newsletter_list.html", {"newsletters": newsletters}
    )


def newsletter_detail(request, pk):
    """Show one newsletter and its articles."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    context = {
        "newsletter": newsletter,
        "can_manage": (
            request.user.is_authenticated
            and can_manage(request.user, newsletter)
        ),
    }
    return render(request, "articles/newsletter_detail.html", context)


@login_required
@permission_required("articles.change_newsletter", raise_exception=True)
def newsletter_update(request, pk):
    """Edit a newsletter (author or editor)."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if not can_manage(request.user, newsletter):
        raise Http404
    if request.method == "POST":
        form = NewsletterForm(request.POST, instance=newsletter)
        if form.is_valid():
            form.save()
            return redirect("newsletter_detail", pk=newsletter.pk)
    else:
        form = NewsletterForm(instance=newsletter)
    return render(request, "articles/newsletter_form.html", {"form": form})


@login_required
@permission_required("articles.delete_newsletter", raise_exception=True)
def newsletter_delete(request, pk):
    """Delete a newsletter after confirmation (author or editor)."""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if not can_manage(request.user, newsletter):
        raise Http404
    if request.method == "POST":
        newsletter.delete()
        return redirect("newsletter_list")
    return render(
        request,
        "articles/newsletter_confirm_delete.html",
        {"newsletter": newsletter},
    )
