/*
 * Cookie-банер + Consent Mode v2 (update).
 * GTM тут НЕ вантажиться: це робить gtm-loader.js на кожній сторінці.
 * Cookie вибору: vartis_cookie_consent=v2.a[0|1].m[0|1]
 */
(function () {
  'use strict';

  var COOKIE = 'vartis_cookie_consent';
  var MAX_AGE = 31536000; // 1 рік
  var GA_COOKIE_RE = /^_ga(_.+)?$/;
  var ADS_COOKIES = ['_gcl_au', '_gcl_aw', '_gcl_gb', '_gcl_dc'];

  var root = document.documentElement;
  var banner = document.querySelector('[data-cookie-banner]');
  var prefs = banner ? banner.querySelector('[data-cookie-prefs]') : null;
  var customizeBtn = banner ? banner.querySelector('[data-action="cookie-customize"]') : null;
  var returnFocus = null;

  function attribution() {
    return window.VartisAttribution || null;
  }

  function currentConsent() {
    var c = window.__vartisConsent || {};
    return {
      analytics: c.analytics || 'none',
      marketing: c.marketing || 'none',
      version: c.version || 0
    };
  }

  function writeChoice(analytics, marketing) {
    var secure = window.location.protocol === 'https:' ? '; Secure' : '';
    var value = 'v2.a' + (analytics === 'granted' ? '1' : '0') +
      '.m' + (marketing === 'granted' ? '1' : '0');
    document.cookie = COOKIE + '=' + value + '; Path=/; SameSite=Lax; Max-Age=' + MAX_AGE + secure;
  }

  function deleteNamed(names) {
    var attr = attribution();
    if (!attr) return;
    for (var i = 0; i < names.length; i += 1) attr.deleteCookie(names[i]);
  }

  function setMode(mode) {
    if (!banner) return;
    var isPrefs = mode === 'prefs';
    banner.setAttribute('data-mode', isPrefs ? 'prefs' : 'main');
    if (prefs) prefs.hidden = !isPrefs;
    if (customizeBtn) customizeBtn.setAttribute('aria-expanded', isPrefs ? 'true' : 'false');
  }

  function syncToggles() {
    if (!banner) return;
    var c = currentConsent();
    banner.querySelectorAll('[data-consent-toggle]').forEach(function (input) {
      var kind = input.getAttribute('data-consent-toggle');
      input.checked = c[kind] === 'granted';
    });
  }

  function focusFirstToggle() {
    if (!banner) return;
    var first = banner.querySelector('[data-consent-toggle]');
    if (first) {
      try { first.focus(); } catch (e) { /* noop */ }
    }
  }

  function showBanner(mode) {
    if (!banner) return;
    root.removeAttribute('data-cookie-consent');
    syncToggles();
    setMode(mode || 'main');
    banner.hidden = false;
    banner.removeAttribute('hidden');
  }

  function hideBanner() {
    if (!banner) return;
    banner.hidden = true;
    setMode('main');
    if (returnFocus && document.contains(returnFocus)) {
      try { returnFocus.focus(); } catch (e) { /* noop */ }
    }
    returnFocus = null;
  }

  function applyChoice(analytics, marketing) {
    var prev = currentConsent();
    writeChoice(analytics, marketing);
    window.__vartisConsent = { analytics: analytics, marketing: marketing, version: 2 };

    window.dataLayer = window.dataLayer || [];
    if (typeof window.gtag === 'function') {
      window.gtag('consent', 'update', {
        analytics_storage: analytics,
        ad_storage: marketing,
        ad_user_data: marketing,
        ad_personalization: marketing
      });
    }
    window.dataLayer.push({
      event: 'cookie_consent_update',
      consent_analytics: analytics,
      consent_marketing: marketing
    });

    var attr = attribution();
    if (analytics !== 'granted' && attr) {
      attr.deleteCookiesMatching(function (name) { return GA_COOKIE_RE.test(name); });
    }
    if (marketing !== 'granted') {
      deleteNamed(ADS_COOKIES);
      if (attr) attr.clearAll();
    } else if (prev.marketing !== 'granted' && attr) {
      attr.promote();
    }

    var detail = { analytics: analytics, marketing: marketing, previous: prev };
    var event;
    try {
      event = new CustomEvent('vartisConsentChanged', { detail: detail });
    } catch (e) {
      event = document.createEvent('CustomEvent');
      event.initCustomEvent('vartisConsentChanged', false, false, detail);
    }
    document.dispatchEvent(event);

    root.setAttribute('data-cookie-consent', 'set');
    hideBanner();
  }

  function toggleValue(kind) {
    if (!banner) return 'denied';
    var input = banner.querySelector('[data-consent-toggle="' + kind + '"]');
    return input && input.checked ? 'granted' : 'denied';
  }

  if (banner) {
    if (currentConsent().version === 2) {
      banner.hidden = true;
    } else {
      showBanner('main');
    }

    banner.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('[data-action]') : null;
      if (!btn || !banner.contains(btn)) return;
      var action = btn.getAttribute('data-action');
      if (action === 'cookie-accept-all') {
        applyChoice('granted', 'granted');
      } else if (action === 'cookie-reject') {
        applyChoice('denied', 'denied');
      } else if (action === 'cookie-customize') {
        var open = banner.getAttribute('data-mode') !== 'prefs';
        if (open) syncToggles();
        setMode(open ? 'prefs' : 'main');
        if (open) focusFirstToggle();
      } else if (action === 'cookie-save') {
        applyChoice(toggleValue('analytics'), toggleValue('marketing'));
      }
    });

    banner.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      // Закрити без змін лише якщо вибір уже зроблено раніше (відкрито з «Налаштування cookie»).
      if (currentConsent().version === 2) {
        root.setAttribute('data-cookie-consent', 'set');
        hideBanner();
      } else if (banner.getAttribute('data-mode') === 'prefs') {
        setMode('main');
        if (customizeBtn) {
          try { customizeBtn.focus(); } catch (err) { /* noop */ }
        }
      }
    });
  }

  // «Налаштування cookie» у футері та на сторінці політики:
  // НЕ стирає вибір, НЕ чіпає __vartisGtmLoaded, НЕ перезавантажує GTM.
  document.addEventListener('click', function (e) {
    var trigger = e.target.closest ? e.target.closest('[data-action="reset-cookies"]') : null;
    if (!trigger) return;
    e.preventDefault();
    returnFocus = trigger;
    showBanner('prefs');
    focusFirstToggle();
  });
})();
