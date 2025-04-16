import uuid
from django.db import models
from django.db.models import PROTECT
from django.utils.html import format_html

from alalyzer import analyzer, syntax_analyzer
from alalyzer.translation import dep_translation_ru, pos_translation_ru, dep_underline_styles


class UploadedFile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    file = models.FileField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    session_key = models.CharField(max_length=40, blank=True, null=True)

    def __str__(self):
        return self.name


class Sentence(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    text = models.TextField()
    start = models.IntegerField()
    end = models.IntegerField()
    svg = models.TextField()
    keywords = models.JSONField(default=list)
    file = models.ForeignKey(UploadedFile, on_delete=PROTECT, null=True)

    def words(self):
        return Word.objects.filter(sentence=self)

    @property
    def span(self):
        return format_html(self.explain_dep())

    def explain_dep(self):
        text = self.svg
        for eng_label, ru_label in dep_translation_ru.items():
            text = text.replace(eng_label, ru_label)
        for eng_label, ru_label in pos_translation_ru.items():
            text = text.replace(eng_label, ru_label)
        return text


class Word(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    word = models.CharField(max_length=64)
    lemma = models.CharField(max_length=64)
    pos = models.CharField(max_length=8)
    tag = models.CharField(max_length=8)
    dep = models.CharField(max_length=8)
    sense = models.TextField()
    definition = models.TextField()
    lexical_category = models.TextField()
    synonyms = models.JSONField(default=list)
    antonyms = models.JSONField(default=list)
    hypernyms = models.JSONField(default=list)
    hyponyms = models.JSONField(default=list)
    holonyms = models.JSONField(default=list)
    meronyms = models.JSONField(default=list)
    entailments = models.JSONField(default=list)
    causes = models.JSONField(default=list)
    path_similarity = models.FloatField(default=None, null=True)
    depth = models.IntegerField(default=None, null=True)
    concept_hierarchy = models.JSONField(default=list)
    semantics = models.JSONField(default=dict)
    possible = models.JSONField(default=list)
    sentence = models.ForeignKey(Sentence, on_delete=PROTECT, null=True)
    file = models.ForeignKey(UploadedFile, on_delete=PROTECT, null=True)

    @property
    def span(self):
        underline_class = f" syntax-{self.dep_styles}" if self.dep_styles else ""
        return format_html(
            '<span class="word{}" data-id="{}">{}</span>',
            underline_class,
            self.id,
            self.word,
        )

    @property
    def part_of_speech(self):
        return analyzer.explain_pos(self.pos)

    @property
    def tag_explained(self):
        return analyzer.explain_tag(self.tag)

    @property
    def lemma_stem(self):
        return analyzer.stem(self.lemma)

    @property
    def dep_explained(self):
        return syntax_analyzer.explain_dep(self.dep.lower())

    @property
    def dep_styles(self):
        return dep_underline_styles.get(self.dep.lower())
