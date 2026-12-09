from django.urls import include, re_path

from pretix.multidomain import event_url

from .views import MetaPixelSettings, mark_tracked, pixel_js

event_patterns = [
    re_path(r"^meta_pixel/", include([
        event_url(r"^pixel\.js$", pixel_js, name="js", require_live=False),
        event_url(r"^tracked/(?P<order>[^/]+)/(?P<secret>[A-Za-z0-9]+)/$", mark_tracked, name="mark",
                  require_live=False),
    ])),
]

urlpatterns = [
    re_path(r"^control/event/(?P<organizer>[^/]+)/(?P<event>[^/]+)/meta_pixel/settings$",
            MetaPixelSettings.as_view(), name="settings"),
]
