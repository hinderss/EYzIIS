from django.core.management.base import BaseCommand
from search.models import Document
from search.utils import extract_keywords_tfidf


class Command(BaseCommand):
    help = 'Пересчитывает ключевые слова для всех существующих документов'

    def handle(self, *args, **options):
        documents = Document.objects.all()
        total_count = documents.count()

        self.stdout.write(
            self.style.SUCCESS(
                f'Начинаю пересчет ключевых слов для {total_count} документов...'
            )
        )

        updated_count = 0

        for i, doc in enumerate(documents, 1):
            if not doc.content or doc.content.strip() == '':
                self.stdout.write(
                    self.style.WARNING(
                        f'[{i}/{total_count}] Документ {doc.id} пропущен (пустой контент)'
                    )
                )
                continue

            other_docs_content = Document.objects.exclude(
                id=doc.id
            ).exclude(
                content=''
            ).values_list('content', flat=True)

            new_keywords = extract_keywords_tfidf(
                doc.content,
                list(other_docs_content)
            )

            if new_keywords != doc.keywords:
                doc.keywords = new_keywords
                doc.save(update_fields=['keywords'])
                updated_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'[{i}/{total_count}] Документ {doc.id} обновлен'
                    )
                )
            else:
                self.stdout.write(
                    f'[{i}/{total_count}] Документ {doc.id} без изменений'
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово! Обработано {total_count} документов, обновлено {updated_count}'
            )
        )