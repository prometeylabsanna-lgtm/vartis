/*
 * Google Tag Manager: вантажиться завжди, ПІСЛЯ consent-default.js.
 * Згоду контролює Consent Mode v2, а не факт завантаження контейнера.
 */
(function () {
  'use strict';

  if (window.__vartisGtmLoaded) return;
  var gtmId = document.documentElement.dataset ? document.documentElement.dataset.gtmId : '';
  if (!gtmId) return;
  window.__vartisGtmLoaded = true;

  window.dataLayer = window.dataLayer || [];
  window.dataLayer.push({ 'gtm.start': Date.now(), event: 'gtm.js' });

  var script = document.createElement('script');
  script.async = true;
  script.src = 'https://www.googletagmanager.com/gtm.js?id=' + encodeURIComponent(gtmId);
  var first = document.getElementsByTagName('script')[0];
  if (first && first.parentNode) {
    first.parentNode.insertBefore(script, first);
  } else {
    (document.head || document.documentElement).appendChild(script);
  }
})();
