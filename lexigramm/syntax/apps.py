from django.apps import AppConfig
from django.conf import settings
from django.templatetags.static import static


class SyntaxConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'syntax'