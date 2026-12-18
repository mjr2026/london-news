"""Forms for registration, articles, newsletters and subscriptions."""

from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User, Article, Newsletter


class RegistrationForm(UserCreationForm):
    """Sign-up form: username, email, password and role."""

    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ["username", "email", "role"]


class ArticleForm(forms.ModelForm):
    """Form for a journalist to write or edit an article."""

    class Meta:
        model = Article
        fields = ["title", "content", "publisher"]


class NewsletterForm(forms.ModelForm):
    """Form to create or edit a newsletter."""

    class Meta:
        model = Newsletter
        fields = ["title", "description", "articles"]
        widgets = {"articles": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        """Only offer approved articles to choose for the newsletter."""
        super().__init__(*args, **kwargs)
        self.fields["articles"].queryset = Article.objects.filter(
            approved=True
        )
