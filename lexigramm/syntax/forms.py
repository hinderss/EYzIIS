from django import forms

from alalyzer.translation import tags_translation_ru, pos_translation_ru, dep_translation_ru
from syntax.models import Word

PARTS_OF_SPEECH = [
    ('VERB', 'Глагол'),
    ('NOUN', 'Существительное'),
    ('ADJ', 'Прилагательное'),
    ('ADV', 'Наречие'),
]

FEATURES_BY_POS = {
    'VERB': [
        ('VBD', 'Прошедшее время'),
        ('VBZ', '3-е лицо единственного числа настоящего времени'),
        ('VBG', 'Герундий/причастие настоящего времени'),
        ('VBN', 'Причастие прошедшего времени'),
        ('VB', 'Базовая форма'),
    ],
    'NOUN': [
        ('NN', 'Единственное число'),
        ('NNS', 'Множественное число'),
        ('NNP', 'Имя собственное, единственное число'),
        ('NNPS', 'Имя собственное, множественное число'),
    ],
    'ADJ': [
        ('JJ', 'Прилагательное'),
        ('JJR', 'Сравнительная степень'),
        ('JJS', 'Превосходная степень'),
    ],
    'ADV': [
        ('RB', 'Наречие'),
        ('RBR', 'Сравнительная степень'),
        ('RBS', 'Превосходная степень'),
    ],
}


TAG_CHOICES = [(key, f"{key} - {value}") for key, value in tags_translation_ru.items()]
POS_CHOICES = [(key, f"{key} - {value}") for key, value in pos_translation_ru.items()]
DEP_CHOICES = [(key, f"{key} - {value}") for key, value in dep_translation_ru.items()]


class ListAsLinesField(forms.Field):
    widget = forms.Textarea

    def to_python(self, value):
        if isinstance(value, list):
            return value
        if not value:
            return []
        return [line.strip() for line in value.splitlines() if line.strip()]

    def validate(self, value):
        super().validate(value)
        if not isinstance(value, list):
            raise forms.ValidationError("Invalid format. Expected a list of strings.")

    def prepare_value(self, value):
        if isinstance(value, list):
            return '\n'.join(value)
        return value


class WordForm(forms.ModelForm):
    word = forms.CharField(label="Слово")
    lemma = forms.CharField(label="Лемма")
    pos = forms.ChoiceField(choices=POS_CHOICES, label="Часть речи")
    tag = forms.ChoiceField(choices=TAG_CHOICES, label="Грамматический тег")
    dep = forms.ChoiceField(choices=DEP_CHOICES, label="Синтаксическая роль")

    sense = forms.CharField(label="Определение 1")
    definition = forms.CharField(label="Определение 2")
    synonyms = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    antonyms = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    hypernyms = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    hyponyms = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    holonyms = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    meronyms = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    entailments = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    causes = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))
    concept_hierarchy = ListAsLinesField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 40}))

    class Meta:
        model = Word
        fields = ['word', 'lemma', 'pos', 'tag', 'dep', 'sense', 'definition', 'synonyms', 'antonyms', 'hypernyms', 'hyponyms', 'holonyms', 'meronyms', 'entailments', 'causes', 'concept_hierarchy']


class SearchForm(forms.Form):
    query = forms.CharField(label="Запрос", max_length=100, required=False)
    pos = forms.ChoiceField(label="Часть речи", choices=[("", "")] + PARTS_OF_SPEECH, required=False)
    tag = forms.ChoiceField(label="Характеристика", choices=[], required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'pos' in self.data:
            pos = self.data['pos']
            self.fields['tag'].choices = [(None, "")] + FEATURES_BY_POS.get(pos, [])
