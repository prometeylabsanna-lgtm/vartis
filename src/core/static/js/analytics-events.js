/*
 * Події dataLayer: generate_lead (лише за HX-Trigger vartisLeadSubmitted)
 * і кліки по контактах. Пушаться незалежно від згоди — Consent Mode
 * вирішує, що з ними робить GTM. user_data — ЛИШЕ при ad_user_data = granted.
 */
(function () {
  'use strict';

  var PUSHED_KEY = 'vartis_pushed_leads';
  var PUSHED_LIMIT = 50;

  function siteLanguage() {
    var lang = String(document.documentElement.lang || 'uk').toLowerCase().slice(0, 2);
    return lang === 'en' ? 'en' : 'uk';
  }

  function push(payload) {
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(payload);
  }

  function readPushed() {
    try {
      var raw = window.sessionStorage.getItem(PUSHED_KEY);
      var list = raw ? JSON.parse(raw) : [];
      return Array.isArray(list) ? list : [];
    } catch (e) {
      return [];
    }
  }

  var pushedInMemory = {};

  function alreadyPushed(leadId) {
    if (pushedInMemory[leadId]) return true;
    return readPushed().indexOf(leadId) !== -1;
  }

  function markPushed(leadId) {
    pushedInMemory[leadId] = true;
    var list = readPushed();
    list.push(leadId);
    if (list.length > PUSHED_LIMIT) list = list.slice(list.length - PUSHED_LIMIT);
    try {
      window.sessionStorage.setItem(PUSHED_KEY, JSON.stringify(list));
    } catch (e) { /* Safari private */ }
  }

  function normalizeEmail(value) {
    return String(value || '').replace(/^\s+|\s+$/g, '').toLowerCase();
  }

  /* E.164: +380XXXXXXXXX. 0XXXXXXXXX → +380XXXXXXXXX; 380… → +380…; +… → + і цифри. */
  function normalizePhone(value) {
    var raw = String(value || '').replace(/^\s+|\s+$/g, '');
    if (!raw) return '';
    var digits = raw.replace(/\D/g, '');
    if (!digits) return '';
    if (raw.charAt(0) === '+') return '+' + digits;
    if (digits.indexOf('380') === 0) return '+' + digits;
    if (digits.charAt(0) === '0' && digits.length === 10) return '+38' + digits;
    return '';
  }

  function buildUserData(contact) {
    if (!contact) return null;
    var data = {};
    var email = normalizeEmail(contact.email);
    var phone = normalizePhone(contact.phone);
    if (email) data.email = email;
    if (phone) data.phone_number = phone;
    return (data.email || data.phone_number) ? data : null;
  }

  document.addEventListener('vartisLeadSubmitted', function (e) {
    var detail = (e && e.detail) || {};
    var leadId = String(detail.lead_id || '');
    var formId = String(detail.form_id || '');
    var store = window.VartisLeadForm;
    // Контакти забираємо (і видаляємо з памʼяті) завжди — навіть без згоди.
    var contact = store && typeof store.takeContact === 'function'
      ? store.takeContact(leadId, formId)
      : null;
    if (!leadId || alreadyPushed(leadId)) return;
    markPushed(leadId);

    var payload = {
      event: 'generate_lead',
      form_id: formId,
      form_type: String(detail.form_type || ''),
      form_location: window.location.pathname,
      lead_id: leadId,
      site_language: siteLanguage()
    };
    if ((window.__vartisConsent || {}).marketing === 'granted') {
      var userData = buildUserData(contact);
      if (userData) payload.user_data = userData;
    }
    push(payload);
  });

  function linkLocation(link) {
    var marked = link.closest('[data-location]');
    if (marked) return marked.getAttribute('data-location');
    if (link.closest('header, .site-header, .mobile-nav, #mobile-nav')) return 'header';
    if (link.closest('footer, .site-footer')) return 'footer';
    if (document.body && document.body.getAttribute('data-page') === 'contacts') return 'contacts_page';
    return 'content';
  }

  function messengerFor(href) {
    var url;
    try {
      url = new URL(href, window.location.href);
    } catch (e) {
      return '';
    }
    var host = url.hostname.replace(/^www\./, '').toLowerCase();
    var path = url.pathname.toLowerCase();
    if (host === 'wa.me' || host === 'api.whatsapp.com' || host === 'whatsapp.com') return 'whatsapp';
    if ((host === 't.me' || host === 'telegram.me') && path.indexOf('/share') !== 0) return 'telegram';
    if (host === 'signal.me') return 'signal';
    return '';
  }

  document.addEventListener('click', function (e) {
    var link = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!link) return;
    var href = link.getAttribute('href') || '';
    var lower = href.toLowerCase();
    var payload = null;
    if (lower.indexOf('tel:') === 0) {
      payload = { event: 'click_phone' };
    } else if (lower.indexOf('mailto:') === 0) {
      payload = { event: 'click_email' };
    } else {
      var messenger = messengerFor(href);
      if (messenger) payload = { event: 'click_messenger', messenger: messenger };
    }
    if (!payload) return;
    payload.site_language = siteLanguage();
    payload.link_location = linkLocation(link);
    push(payload);
  });
})();
