import pandas as pd
from django.core.management.base import BaseCommand
from corpus.models import TextDocument, Genre
import uuid

from corpus.utils import prepare_text


class Command(BaseCommand):
    help = 'Load data from Excel and text file into Genre and TextDocument models'

    def add_arguments(self, parser):
        parser.add_argument('excel_file_path', type=str, help='Path to the Excel file')
        parser.add_argument('text_file_path', type=str, help='Path to the text file')

    def handle(self, *args, **kwargs):
        excel_file_path = kwargs['excel_file_path']
        text_file_path = kwargs['text_file_path']

        try:
            subgenres_df = pd.read_excel(excel_file_path, sheet_name='subgenres', engine='openpyxl')
            fic_acad_df = pd.read_excel(excel_file_path, sheet_name='fic-acad', engine='openpyxl')

            genre_dict = {}

            unique_subgens = fic_acad_df['subgen'].unique()

            for index, row in subgenres_df.iterrows():
                if row['subgenre'] in unique_subgens:
                    genre_code = row['genre']
                    subgenre = row['subgenre']
                    genre_name = row['name']

                    genre, created = Genre.objects.get_or_create(
                        genre=genre_code,
                        subgenre=subgenre,
                        defaults={'name': genre_name}
                    )
                    genre_dict[(genre_code, subgenre)] = genre

            with open(text_file_path, 'r', encoding='utf-8') as text_file:
                for line in text_file:
                    line = line.strip()

                    if line.startswith('@@'):
                        parts = line.split(' ', 1)

                        text_id = int(parts[0][2:])

                        content = parts[1] if len(parts) > 1 else ''

                        row = fic_acad_df[fic_acad_df['textID'] == text_id]

                        if not row.empty:
                            genre_code = row['genre'].values[0]
                            subgenre = row['subgen'].values[0]
                            year = row['year'].values[0]
                            source = row['source'].values[0]
                            title = row['title'].values[0]
                            author = row['author'].values[0]
                            pub_info = row['pubInfo1'].values[0]

                            genre = genre_dict.get((genre_code, subgenre))

                            if genre:
                                text_doc = TextDocument(
                                    text_id=text_id,
                                    genre=genre,
                                    year=year,
                                    source=source,
                                    title=title,
                                    author=author,
                                    pub_info=pub_info,
                                    content=prepare_text(content)
                                )
                                text_doc.save()
                                self.stdout.write(self.style.SUCCESS(f'Successfully created TextDocument: {text_doc.title}'))
                            else:
                                self.stdout.write(self.style.WARNING(f'Genre not found for textID = {text_id}'))
                        else:
                            self.stdout.write(self.style.WARNING(f'No row found in Excel for textID = {text_id}'))
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f'File not found: {excel_file_path} or {text_file_path}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'An error occurred: {str(e)}'))