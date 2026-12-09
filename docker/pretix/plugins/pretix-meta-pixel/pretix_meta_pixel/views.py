import hmac
from pathlib import Path

from django import forms
from django.http import Http404, HttpResponse
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from pretix.base.forms import SettingsForm
from pretix.base.models import Event, Order
from pretix.control.views.event import (
    EventSettingsFormView, EventSettingsViewMixin,
)

from .signals import LOG_ACTION, purchase_already_tracked

PIXEL_JS = (Path(__file__).parent / "pixel.js").read_text(encoding="utf-8")


def pixel_js(request, **kwargs):
    response = HttpResponse(PIXEL_JS, content_type="application/javascript; charset=utf-8")
    response["Cache-Control"] = "public, max-age=3600"
    return response


@csrf_exempt
@require_POST
def mark_tracked(request, order, secret, **kwargs):
    """Called by pixel.js after fbq('track', 'Purchase'), so the order page never renders it again."""
    try:
        o = Order.objects.get(event=request.event, code=order)
    except Order.DoesNotExist:
        raise Http404()
    if not hmac.compare_digest(o.secret.lower(), secret.lower()):
        raise Http404()
    if o.status == Order.STATUS_PAID and not purchase_already_tracked(o):
        o.log_action(LOG_ACTION, data={"value": str(o.total), "currency": request.event.currency})
    return HttpResponse(status=204)


class MetaPixelSettingsForm(SettingsForm):
    meta_pixel_id = forms.RegexField(
        label=_("Meta Pixel ID"),
        regex=r"^\d{5,20}$",
        required=False,
        help_text=_("Numeric pixel ID. Leave empty to disable the pixel for this event."),
    )
    meta_pixel_privacy_url = forms.URLField(
        label=_("Privacy / cookie policy URL"),
        required=False,
        help_text=_("Shown in the cookie consent dialog next to Meta Pixel."),
    )


class MetaPixelSettings(EventSettingsViewMixin, EventSettingsFormView):
    model = Event
    form_class = MetaPixelSettingsForm
    template_name = "pretix_meta_pixel/settings.html"
    permission = "event.settings.general:write"

    def get_success_url(self) -> str:
        return reverse("plugins:pretix_meta_pixel:settings", kwargs={
            "organizer": self.request.event.organizer.slug,
            "event": self.request.event.slug,
        })
