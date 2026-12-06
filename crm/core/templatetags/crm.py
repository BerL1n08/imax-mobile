from django import template

register = template.Library()


@register.filter
def som(value):
    """12345678 -> '12 345 678 so'm'."""
    try:
        n = int(value or 0)
    except (TypeError, ValueError):
        return value
    sign = "-" if n < 0 else ""
    return f"{sign}{abs(n):,}".replace(",", " ") + " so'm"


@register.filter
def num(value):
    try:
        return f"{int(value or 0):,}".replace(",", " ")
    except (TypeError, ValueError):
        return value


@register.simple_tag(takes_context=True)
def qs(context, **kwargs):
    """Joriy GET parametrlarni saqlagan holda bittasini almashtiradi (sahifalash uchun)."""
    params = context["request"].GET.copy()
    for k, v in kwargs.items():
        if v in (None, ""):
            params.pop(k, None)
        else:
            params[k] = v
    return "?" + params.urlencode() if params else "?"
