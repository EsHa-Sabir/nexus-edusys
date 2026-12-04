from django import template

register = template.Library()

@register.filter(name='get_item')
def get_item(dictionary, key):
    """
    Template mein dictionary ki key ke zariye value fetch karne ke liye custom filter.
    """
    if dictionary:
        return dictionary.get(key)
    return None