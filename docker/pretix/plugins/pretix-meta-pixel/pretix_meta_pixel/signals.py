from django.dispatch import receiver
from django.urls import resolve, reverse
from django.utils.html import format_html, json_script
from django.utils.translation import gettext_lazy as _

from pretix.base.logentrytypes import OrderLogEntryType, log_entry_types
from pretix.base.middleware import add_to_response_csp_via_request
from pretix.base.models import Order
from pretix.control.signals import nav_event_settings
from pretix.multidomain.urlreverse import eventreverse
from pretix.presale.cookies import CookieProvider, UsageClass
from pretix.presale.signals import (
    html_head, order_info_top, register_cookie_providers,
)

from . import __version__

COOKIE_PROVIDER_ID = "meta_pixel"
LOG_ACTION = "pretix_meta_pixel.purchase_tracked"

# Only what fbevents.js needs; merged into pretix' own CSP, never replacing it.
CSP = {
    "script-src": ["https://connect.facebook.net"],
    "connect-src": ["https://www.facebook.com", "https://connect.facebook.net"],
    "img-src": ["https://www.facebook.com"],
    "frame-src": ["https://www.facebook.com"],
}


def get_pixel_id(event):
    return (event.settings.get("meta_pixel_id", as_type=str, default="") or "").strip()


def purchase_already_tracked(order):
    return order.all_logentries().filter(action_type=LOG_ACTION).exists()


@log_entry_types.new_from_dict({
    LOG_ACTION: _("Meta Pixel: Purchase event was sent to Meta."),
})
class MetaPixelPurchaseLogEntryType(OrderLogEntryType):
    pass


@receiver(register_cookie_providers, dispatch_uid="meta_pixel_cookie_providers")
def cookie_providers(sender, request, **kwargs):
    if not get_pixel_id(sender):
        return []
    return [CookieProvider(
        identifier=COOKIE_PROVIDER_ID,
        provider_name="Meta Pixel",
        usage_classes=[UsageClass.MARKETING],
        privacy_url=sender.settings.get("meta_pixel_privacy_url", as_type=str, default="") or None,
    )]


@receiver(html_head, dispatch_uid="meta_pixel_html_head")
def pixel_head(sender, request, **kwargs):
    pixel_id = get_pixel_id(sender)
    if not pixel_id:
        return ""
    if getattr(request, "pci_dss_payment_page", False):
        # Keep third-party scripts off payment pages.
        return ""
    if hasattr(request, "_csp_to_merge"):
        add_to_response_csp_via_request(request, CSP)
    config = {"pixel_id": pixel_id, "consent_key": COOKIE_PROVIDER_ID}
    js_url = eventreverse(sender, "plugins:pretix_meta_pixel:js") + "?v=" + __version__
    return json_script(config, "meta-pixel-config") + format_html('<script src="{}" defer></script>', js_url)


@receiver(order_info_top, dispatch_uid="meta_pixel_order_info_top")
def purchase_data(sender, order, request, **kwargs):
    if not get_pixel_id(sender):
        return ""
    if order.status != Order.STATUS_PAID or order.testmode:
        return ""
    if purchase_already_tracked(order):
        return ""
    positions = list(order.positions.all())
    data = {
        "order": order.code,
        "value": float(order.total),
        "currency": sender.currency,
        "content_ids": sorted({str(p.item_id) for p in positions}),
        "num_items": len(positions),
        "mark_url": eventreverse(sender, "plugins:pretix_meta_pixel:mark", kwargs={
            "order": order.code,
            "secret": order.secret,
        }),
    }
    return json_script(data, "meta-pixel-purchase")


@receiver(nav_event_settings, dispatch_uid="meta_pixel_nav")
def navbar_settings(sender, request, **kwargs):
    if not request.user.has_event_permission(request.organizer, request.event, "event.settings.general:write",
                                             request=request):
        return []
    url = resolve(request.path_info)
    return [{
        "label": _("Meta Pixel"),
        "url": reverse("plugins:pretix_meta_pixel:settings", kwargs={
            "event": request.event.slug,
            "organizer": request.organizer.slug,
        }),
        "active": url.namespace == "plugins:pretix_meta_pixel",
    }]
