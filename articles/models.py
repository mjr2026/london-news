"""Database models for the news site: User, Publisher, Article, Newsletter."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """A user with a role, plus a reader's subscriptions.

    The user can be either a reader, journalist or editor. But only readers
    can be subscribed to publishers or to journalists. Their role decides
    which permission group they join.
    """

    ROLE_CHOICES = [
        ("reader", "Reader"),
        ("journalist", "Journalist"),
        ("editor", "Editor"),
    ]
    role = models.CharField(
        max_length=20, choices=ROLE_CHOICES, default="reader"
    )

    # Reader-only fields
    subscribed_publishers = models.ManyToManyField(
        "Publisher", blank=True, related_name="subscribers"
    )
    subscribed_journalists = models.ManyToManyField(
        "self", symmetrical=False, blank=True, related_name="followers"
    )


class Publisher(models.Model):
    """A publication with editors and journalists.

    A user can belong to many different publishers, and a publisher can
    have several editors and journalists. Readers can subscribe to a
    publisher. Articles can be linked to a publisher, or have none if
    they're independent.
    """

    name = models.CharField(max_length=100)
    editors = models.ManyToManyField(
        User, blank=True, related_name="editor_of"
    )
    journalists = models.ManyToManyField(
        User, blank=True, related_name="journalist_of"
    )

    def __str__(self):
        return self.name


class Article(models.Model):
    """A news article, written by a journalist, optionally for a publisher.

    New articles start unapproved. An editor must approve them before they
    appear publicly. ``publisher`` is empty for independent articles.
    """

    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="articles",
    )
    publisher = models.ForeignKey(
        Publisher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    approved = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class Newsletter(models.Model):
    """A curated collection of articles.

    An article can appear in several newsletters. Journalists and editors
    create them.
    """

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="newsletters"
    )
    articles = models.ManyToManyField(Article, blank=True)

    def __str__(self):
        return self.title
