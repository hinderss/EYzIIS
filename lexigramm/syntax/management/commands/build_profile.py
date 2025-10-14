from django.core.management.base import BaseCommand
from search.models import Document
from search.utils import extract_keywords_tfidf
from syntax.views import build_language_profiles


class Command(BaseCommand):
    help = ''

    def handle(self, *args, **options):
        build_language_profiles()

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово! Обработано документов,'
            )
        )