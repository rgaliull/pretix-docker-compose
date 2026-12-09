from django.utils.translation import gettext_lazy as _

from pretix.base.plugins import PluginConfig

from . import __version__


class PluginApp(PluginConfig):
    name = "pretix_meta_pixel"
    verbose_name = "Meta Pixel"

    class PretixPluginMeta:
        name = _("Meta Pixel")
        author = "pretix-meta-pixel contributors"
        description = _(
            "Sends PageView and Purchase events to a Meta Pixel. The pixel is loaded only after the "
            "visitor consents to marketing cookies via the pretix cookie consent dialog or the widget."
        )
        category = "INTEGRATION"
        visible = True
        version = __version__
        compatibility = "pretix>=2026.7.0"
        settings_links = [
            ((_("Settings"), _("Meta Pixel")), "plugins:pretix_meta_pixel:settings", {}),
        ]

    def ready(self):
        from . import signals  # NOQA
