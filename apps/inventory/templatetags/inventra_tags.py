"""Custom template tags for Inventra."""

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def query_replace(context, **kwargs) -> str:
    """Return URL-encoded query parameters preserving active filters."""
    request = context["request"]
    params = request.GET.copy()
    for key, value in kwargs.items():
        params[key] = str(value)
    return params.urlencode()
