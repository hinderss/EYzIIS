import re
import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from alalyzer import analyzer


class Genre(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    genre = models.CharField(max_length=6)
    subgenre = models.IntegerField()
    name = models.CharField(max_length=255)
    genre_explained = models.CharField(max_length=255, null=True, blank=True)
    subgenre_explained = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"{self.genre_explained} - {self.subgenre_explained}"


class TextDocument(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    text_id = models.IntegerField(default=0)
    genre = models.ForeignKey(Genre, on_delete=models.PROTECT)
    year = models.SmallIntegerField()
    source = models.TextField()
    title = models.TextField()
    author = models.TextField(blank=True)
    pub_info = models.TextField()
    content = models.TextField()

    @property
    def num_words(self) -> int:
        return WordTextDocument.objects.filter(text_document=self).count()

    @property
    def num_sentences(self) -> int:
        return WordTextDocument.objects.filter(text_document=self) \
            .values_list("sentence", flat=True) \
            .distinct() \
            .count()

    @property
    def safe_author(self):
        if self.author in ["nan", "", None]:
            return "-"
        else:
            return self.author

    def span(self):
        return format_html(
            '<span class="document-title" data-title="{}" data-genre="{}" data-subgenre="{}" data-year="{}" '
            'data-source="{}" data-author="{}" data-pub-info="{}" data-words="{}" data-sentences="{}">{}</span>',
            self.title,
            self.genre.genre_explained,
            self.genre.subgenre_explained,
            self.year,
            self.source,
            self.safe_author,
            self.pub_info,
            self.num_words,
            self.num_sentences,
            self.full_title,
        )

    @property
    def full_title(self):
        return f"{self.safe_author}. {self.title}, {self.year}"

    def __str__(self):
        return self.title


class Word(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    word = models.CharField(max_length=64)
    lemma = models.CharField(max_length=64)
    pos = models.CharField(max_length=8)
    tag = models.CharField(max_length=8)
    suffix = models.CharField(max_length=64)
    stem = models.CharField(max_length=64)
    text = models.ManyToManyField(TextDocument, through='WordTextDocument', related_name='words')

    @property
    def abs_frequency(self) -> int:
        return WordTextDocument.objects.filter(
            word__word__iexact=self.word,
            word__lemma__iexact=self.lemma,
            word__pos=self.pos,
            word__tag=self.tag,
        ).exclude(word__word__regex=r'[^\w\s]').count()

    @property
    def rel_frequency(self) -> float:
        total = Word.objects.all().count()
        return (self.abs_frequency / total) * settings.NORMALIZATION_FACTOR

    @property
    def part_of_speech(self):
        return analyzer.explain_pos(self.pos)

    @property
    def tag_explained(self):
        return analyzer.explain_tag(self.tag)

    @property
    def lemma_stem(self):
        return analyzer.stem(self.lemma)

    def __repr__(self):
        return self.word


class Sentence(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    text = models.TextField()
    start = models.IntegerField()
    end = models.IntegerField()
    span = models.TextField(blank=True)

    @property
    def tokens(self):
        return Word.objects.filter(wordtextdocument__sentence=self).exclude(pos="PUNCT").order_by("wordtextdocument__index")

    @property
    def make_span(self):
        words = re.split(r"[\s']+", str(self.text))
        result = ""
        for word, token in zip(words, self.tokens):
            result += format_html(
                '<span class="word" data-id="{}">{}</span> ',
                token.id,
                "don'" if word.lower() == "don" else word,
            )
        return mark_safe(result.strip())


class WordTextDocument(models.Model):
    word = models.ForeignKey(Word, on_delete=models.CASCADE)
    text_document = models.ForeignKey(TextDocument, on_delete=models.CASCADE)
    index = models.IntegerField()
    sentence = models.ForeignKey(Sentence, on_delete=models.CASCADE)

    def __repr__(self):
        return str(self.word.word)

    class Meta:
        unique_together = ('word', 'text_document', 'index')
