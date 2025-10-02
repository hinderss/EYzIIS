import uuid
from django.db import models


class Document(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.TextField()
    content = models.TextField()
    keywords = models.JSONField(
        default=list,
        blank=True,
        help_text="Список ключевых слов документа"
    )
    url = models.URLField(blank=True)

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not isinstance(self.keywords, list):
            self.keywords = []
        super().save(*args, **kwargs)

    class Meta:
        indexes = [
            models.Index(fields=['keywords']),
        ]


class SearchMetric(models.Model):
    query = models.TextField()
    search_type = models.CharField(max_length=20, default='full_text')
    coverage = models.FloatField(default=0.0)
    term_freq = models.FloatField(default=0.0)
    diversity = models.FloatField(default=0.0)
    precision = models.FloatField(default=0.0)
    recall = models.FloatField(default=0.0)
    f1 = models.FloatField(default=0.0)
    precision_at_10 = models.FloatField(default=0.0)
    avg_precision = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.query} ({self.search_type})"


class Relevance(models.Model):
    query = models.CharField(max_length=255)
    document = models.ForeignKey('Document', on_delete=models.CASCADE, related_name='relevances')
    is_relevant = models.BooleanField(default=True)

    class Meta:
        unique_together = ('query', 'document')
        indexes = [
            models.Index(fields=['query']),
            models.Index(fields=['document']),
        ]

    def __str__(self):
        return f"{self.query} -> {self.document.title} ({'relevant' if self.is_relevant else 'not relevant'})"
