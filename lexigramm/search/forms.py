from django import forms

from .models import Document


class DocumentForm(forms.ModelForm):
    url = forms.URLField(label="Ссылка на страницу")

    class Meta:
        model = Document
        fields = ["url"]


class SearchForm(forms.Form):
    q = forms.CharField(
        label='Поисковый запрос',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Введите слово или фразу для поиска...',
            'class': 'form-control',
        })
    )

    search_type = forms.ChoiceField(
        label='Тип поиска',
        choices=[
            ('full_text', 'Полнотекстовый поиск'),
            ('simple', 'Простой поиск'),
        ],
        required=False,
        initial='full_text',
        # widget=forms.Select(attrs={'class': 'form-select'}),
        widget=forms.HiddenInput(),
    )
