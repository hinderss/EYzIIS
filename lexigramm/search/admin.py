from django.contrib import admin
from .models import Relevance


@admin.register(Relevance)
class RelevanceAdmin(admin.ModelAdmin):
    list_display = ('query', 'document', 'is_relevant')
    list_filter = ('query', 'is_relevant')
    search_fields = ('query', 'document__title')
