from django.core.management.base import BaseCommand
from corpus.models import TextDocument
from alalyzer.text_analyzer import TextAnalyzer
from corpus.utils import process_text


class Command(BaseCommand):
    help = 'Analyze text documents and create Word objects'

    def handle(self, *args, **kwargs):
        text_analyzer = TextAnalyzer()

        total_documents = TextDocument.objects.count()
        processed_documents = 0

        for text_document in TextDocument.objects.all():
            process_text(text_document, analyzer=text_analyzer)

            processed_documents += 1

            progress = (processed_documents / total_documents) * 100

            self.stdout.write(
                self.style.SUCCESS(f'Processed TextDocument: {text_document.title} | Progress: {progress:.2f}%')
            )

        self.stdout.write(self.style.SUCCESS('All text documents processed successfully!'))