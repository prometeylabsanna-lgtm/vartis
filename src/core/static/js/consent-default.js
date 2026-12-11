/*
 * Consent Mode v2: стан за замовчуванням ДО завантаження GTM.
 * Підключається синхронно одразу після <meta charset> (без async/defer).
 */
(function () {
  'use strict';

  var COOKIE = 'vartis_cookie_consent';
  var V2_RE = /^v2\.a([01])\.m([01])$/;

  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };

  window.gtag('consent', 'default', {
    ad_storage: 'denied',
    ad_user_data: 'denied',
    ad_personalization: 'denied',
    analytics_storage: 'denied',
    wait_for_update: 500
  });
  window.gtag('set', 'ads_data_redaction', true);

  function readCookie(name) {
    var parts = document.cookie ? document.cookie.split(';') : [];
    for (var i = 0; i < parts.length; i += 1) {
      var part = parts[i].replace(/^\s+/, '');
      if (part.indexOf(name + '=') === 0) {
        return part.slice(name.length + 1);
      }
    }
    return '';
  }

  var match = V2_RE.exec(readCookie(COOKIE));
  if (match) {
    var analytics = match[1] === '1' ? 'granted' : 'denied';
    var marketing = match[2] === '1' ? 'granted' : 'denied';
    window.__vartisConsent = { analytics: analytics, marketing: marketing, version: 2 };
    window.gtag('consent', 'update', {
      analytics_storage: analytics,
      ad_storage: marketing,
      ad_user_data: marketing,
      ad_personalization: marketing
    });
    document.documentElement.setAttribute('data-cookie-consent', 'set');
  } else {
    // Немає вибору або старий формат «1» — банер показується повторно.
    window.__vartisConsent = { analytics: 'none', marketing: 'none', version: 0 };
  }

  window.VartisConsent = {
    get: function () {
      var c = window.__vartisConsent || {};
      return {
        analytics: c.analytics || 'none',
        marketing: c.marketing || 'none',
        version: c.version || 0
      };
    },
    analyticsGranted: function () {
      return (window.__vartisConsent || {}).analytics === 'granted';
    },
    adUserDataGranted: function () {
      return (window.__vartisConsent || {}).marketing === 'granted';
    }
  };
})();
