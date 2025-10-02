from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def clean_list_string(value):
    """
    Converts a string list like '["a", "b"]' to 'a, b'
    """
    if not value:
        return value
    # Remove the leading and trailing brackets and quotes
    cleaned = value.replace('["', '').replace('"]', '').replace('", "', ', ')
    return mark_safe(cleaned)  # Use mark_safe only if the content is truly safe