from .models import Lead


def crm(request):
    """Har bir sahifada menyuga kerak bo'ladigan ma'lumotlar."""
    if not request.user.is_authenticated:
        return {}
    count = 0
    if request.user.has_perm("core.view_lead"):
        count = Lead.objects.filter(status=Lead.Status.NEW).count()
    return {"new_leads_count": count}
