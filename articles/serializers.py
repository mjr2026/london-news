"""DRF serializers: turn the news models into JSON for the API."""

from rest_framework import serializers
from .models import User, Publisher, Article, Newsletter


class PublisherSerializer(serializers.ModelSerializer):
    """Publisher as JSON: id and name."""

    class Meta:
        model = Publisher
        fields = ["id", "name"]


class UserSerializer(serializers.ModelSerializer):
    """User as JSON: id, username and role (no private details)."""

    class Meta:
        model = User
        fields = ["id", "username", "role"]


class ArticleSerializer(serializers.ModelSerializer):
    """Article as JSON; author, date and approval are set by the server."""

    class Meta:
        model = Article
        fields = [
            "id",
            "title",
            "content",
            "author",
            "publisher",
            "created_at",
            "approved",
        ]
        read_only_fields = ["id", "author", "created_at", "approved"]


class NewsletterSerializer(serializers.ModelSerializer):
    """Newsletter as JSON, with its article IDs; author set by the server."""

    class Meta:
        model = Newsletter
        fields = [
            "id",
            "title",
            "description",
            "author",
            "articles",
            "created_at",
        ]
        read_only_fields = ["id", "author", "created_at"]
