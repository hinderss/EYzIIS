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


class WordForm(forms.ModelForm):
    pos = forms.ChoiceField(choices=POS_CHOICES, label="Часть речи")
    tag = forms.ChoiceField(choices=TAG_CHOICES, label="Грамматический тег")
    dep = forms.ChoiceField(choices=DEP_CHOICES, label="Синтаксическая роль")

    class Meta:
        model = Word
        fields = ['word', 'lemma', 'pos', 'tag', 'dep']



class SearchForm(forms.Form):
    query = forms.CharField(label="Запрос", max_length=100, required=False)
    pos = forms.ChoiceField(label="Часть речи", choices=[("", "")] + PARTS_OF_SPEECH, required=False)
    tag = forms.ChoiceField(label="Характеристика", choices=[], required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'pos' in self.data:
            pos = self.data['pos']
            self.fields['tag'].choices = [(None, "")] + FEATURES_BY_POS.get(pos, [])
