import uuid
import pandas as pd
from django.core.management.base import BaseCommand

from search.models import Document, Relevance
from search.utils import extract_content_from_url, extract_keywords_tfidf


class Command(BaseCommand):
    help = "Импорт документов и релевантности из Excel"

    def add_arguments(self, parser):
        parser.add_argument(
            'excel_file',
            type=str,
            help="Путь к Excel файлу со столбцами: query, url, relevant"
        )

    def handle(self, *args, **options):
        file_path = options['excel_file']
        df = pd.read_excel(file_path, sheet_name="Лист2")

        for idx, row in df.iterrows():
            query = str(row['search_query'])
            url = str(row['wikipedia_url'])
            relevant = bool(row['relevance'])

            self.stdout.write(f"Processing URL: {url} ...")

            # document = Document.objects.filter(url=url)
            # if document.exists():
            #     self.stdout.write(self.style.WARNING(f"Skipped {url}"))
            #     Relevance.objects.update_or_create(
            #         query=query,
            #         document=document.first(),
            #         defaults={'is_relevant': relevant}
            #     )
            #     continue

            extracted_data = extract_content_from_url(url)
            if not extracted_data:
                self.stdout.write(self.style.WARNING(f"No extracted for {url}"))
                continue

            title = extracted_data.get('title', '') or url
            content = extracted_data.get('content', '')

            if not content:
                self.stdout.write(self.style.WARNING(f"No content for {url}"))
                continue

            # Создаём документ
            document, created = Document.objects.get_or_create(
                url=url,
                defaults={
                    'title': title,
                    'content': content,
                    'keywords': []
                }
            )

            # Если контент есть, обновляем keywords
            if content:
                existing_contents = Document.objects.exclude(
                    content=''
                ).exclude(
                    id=document.id
                ).values_list('content', flat=True)
                keywords = extract_keywords_tfidf(content, list(existing_contents))
                document.keywords = keywords
                document.save(update_fields=['keywords', 'title', 'content'])

            # Создаём или обновляем релевантность
            Relevance.objects.update_or_create(
                query=query,
                document=document,
                defaults={'is_relevant': relevant}
            )

            self.stdout.write(self.style.SUCCESS(f"Processed document: {document.title}"))

        self.stdout.write(self.style.SUCCESS("Import finished successfully."))
