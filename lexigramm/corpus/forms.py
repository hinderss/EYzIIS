from django import forms

from alalyzer.translation import tags_translation_ru, pos_translation_ru
from corpus.models import Word, TextDocument, Genre


class SearchForm(forms.Form):
    q = forms.CharField(
        label='Фраза или слово на естественном языке',
        max_length=255,
        required=True,
        widget=forms.TextInput(attrs={
            'placeholder': 'Фрагмент текста (фраза или слово) на естественном языке – запрос корпусному менеджеру'
        })
    )


TAG_CHOICES = [(key, f"{key} - {value}") for key, value in tags_translation_ru.items()]
POS_CHOICES = [(key, f"{key} - {value}") for key, value in pos_translation_ru.items()]


class WordForm(forms.ModelForm):
    pos = forms.ChoiceField(choices=POS_CHOICES, label="Часть речи")
    tag = forms.ChoiceField(choices=TAG_CHOICES, label="Грамматический тег")

    class Meta:
        model = Word
        fields = ['word', 'lemma', 'pos', 'tag', 'suffix', 'stem']


class TextDocumentForm(forms.ModelForm):
    file = forms.FileField(required=False, help_text="Загрузите текстовый документ (TXT, RTF, PDF, DOC, DOCX)")

    genre = forms.ModelChoiceField(
        queryset=Genre.objects.all(),
        label="Жанр",
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    year = forms.IntegerField(label="Год", widget=forms.NumberInput(attrs={'class': 'form-control'}))
    source = forms.CharField(max_length=255, label="Источник", widget=forms.TextInput(attrs={'class': 'form-control'}))
    title = forms.CharField(max_length=255, label="Название", widget=forms.TextInput(attrs={'class': 'form-control'}))
    author = forms.CharField(
        max_length=255,
        label="Автор",
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'}))
    pub_info = forms.CharField(max_length=255, label="Информация о публикации", required=False,
                               widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model = TextDocument
        fields = ['genre', 'year', 'source', 'title', 'author', 'pub_info']

    def clean(self):
        cleaned_data = super().clean()
        file = self.files.get('file')
        if file:
            cleaned_data['content'] = self.extract_text_from_file(file)
        return cleaned_data

    def extract_text_from_file(self, file):
        import magic
        mime = magic.Magic(mime=True)
        file_type = mime.from_buffer(file.read(2048))
        file.seek(0)

        if "text/plain" in file_type:
            return file.read().decode('utf-8')

        elif "application/rtf" in file_type:
            return self.extract_rtf_text(file)

        elif "application/pdf" in file_type:
            return self.extract_pdf_text(file)

        elif ("application/msword" in file_type
              or "application/vnd.openxmlformats-officedocument.wordprocessingml.document" in file_type):
            return self.extract_docx_text(file)

        raise forms.ValidationError("Формат файла не поддерживается. Разрешены TXT, RTF, PDF, DOC, DOCX.")

    @staticmethod
    def extract_rtf_text(file):
        import subprocess
        result = subprocess.run(["unrtf", "--text"], input=file.read(), capture_output=True, text=True)
        return result.stdout.strip()

    @staticmethod
    def extract_pdf_text(file):
        from PyPDF2 import PdfReader
        reader = PdfReader(file)
        text = "\n".join([page.extract_text() or "" for page in reader.pages])
        return text.strip()

    @staticmethod
    def extract_docx_text(file):
        from docx import Document
        doc = Document(file)
        return "\n".join([para.text for para in doc.paragraphs]).strip()
