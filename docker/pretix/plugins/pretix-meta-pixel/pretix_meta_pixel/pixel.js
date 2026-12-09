/* Meta Pixel for pretix. Loaded with `defer` from the pretix_meta_pixel plugin.
 * Nothing is sent to Meta until window.pretix.cookie_consent[consent_key] === true. */
(function () {
    "use strict";

    function readJson(id) {
        var el = document.getElementById(id);
        if (!el) return null;
        try {
            return JSON.parse(el.textContent);
        } catch (e) {
            return null;
        }
    }

    var loaded = false;

    function sendPurchase(p) {
        var key = "meta_purchase_" + p.order;
        try {
            if (window.localStorage.getItem(key)) return;
        } catch (e) { /* storage blocked: rely on the server-side mark */ }

        window.fbq("track", "Purchase", {
            value: p.value,
            currency: p.currency,
            content_ids: p.content_ids,
            content_type: "product",
            num_items: p.num_items
        }, {eventID: p.order});

        try {
            window.localStorage.setItem(key, "1");
        } catch (e) { /* ignore */ }
        try {
            if (window.fetch) {
                window.fetch(p.mark_url, {method: "POST", credentials: "same-origin", keepalive: true})
                    .catch(function () { /* ignore */ });
            }
        } catch (e) { /* ignore */ }
    }

    function loadPixel(cfg) {
        if (loaded) return;
        loaded = true;
        /* Standard Meta base code, without the <noscript> image. */
        !function (f, b, e, v, n, t, s) {
            if (f.fbq) return;
            n = f.fbq = function () {
                n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments);
            };
            if (!f._fbq) f._fbq = n;
            n.push = n;
            n.loaded = !0;
            n.version = "2.0";
            n.queue = [];
            t = b.createElement(e);
            t.async = !0;
            t.src = v;
            s = b.getElementsByTagName(e)[0];
            s.parentNode.insertBefore(t, s);
        }(window, document, "script", "https://connect.facebook.net/en_US/fbevents.js");

        window.fbq("init", cfg.pixel_id);
        window.fbq("track", "PageView");

        var purchase = readJson("meta-pixel-purchase");
        if (purchase) sendPurchase(purchase);
    }

    function hasConsent(consent, key) {
        return !!(consent && consent[key] === true);
    }

    function init() {
        var cfg = readJson("meta-pixel-config");
        if (!cfg || !cfg.pixel_id) return;
        var key = cfg.consent_key || "meta_pixel";

        document.addEventListener("pretix:cookie-consent:change", function (e) {
            try {
                if (hasConsent(e.detail, key)) loadPixel(cfg);
            } catch (err) { /* never break the shop */ }
        });

        var current = window.pretix && window.pretix.cookie_consent;
        if (hasConsent(current, key)) loadPixel(cfg);
    }

    try {
        init();
    } catch (e) { /* never break the shop */ }
})();
