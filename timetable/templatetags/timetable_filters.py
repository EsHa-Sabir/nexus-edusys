from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Dictionary se key ke zariye value nikalne ke liye custom filter."""
    if dictionary and key in dictionary:
        return dictionary[key]
    return None