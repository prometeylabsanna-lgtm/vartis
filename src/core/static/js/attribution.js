/*
 * Атрибуція реклами: gclid / gbraid / wbraid + 5 UTM.
 * ad_storage = granted → cookie (90 днів) + localStorage;
 * denied / none → лише sessionStorage (до кінця сесії вкладки).
 * Регістр значень зберігається. Прямий візит без міток нічого не затирає.
 */
(function () {
  'use strict';

  var KEYS = [
    'gclid', 'gbraid', 'wbraid',
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content'
  ];
  var PREFIX = 'vartis_';
  var MAX_AGE = 7776000; // 90 днів
  var MAX_LEN = 255;

  function secureSuffix() {
    return window.location.protocol === 'https:' ? '; Secure' : '';
  }

  function marketingGranted() {
    return (window.__vartisConsent || {}).marketing === 'granted';
  }

  function readCookie(name) {
    var parts = document.cookie ? document.cookie.split(';') : [];
    for (var i = 0; i < parts.length; i += 1) {
      var part = parts[i].replace(/^\s+/, '');
      if (part.indexOf(name + '=') === 0) {
        try {
          return decodeURIComponent(part.slice(name.length + 1));
        } catch (e) {
          return '';
        }
      }
    }
    return '';
  }

  function cookieNames() {
    var out = [];
    var parts = document.cookie ? document.cookie.split(';') : [];
    for (var i = 0; i < parts.length; i += 1) {
      var name = parts[i].split('=')[0].replace(/^\s+|\s+$/g, '');
      if (name) out.push(name);
    }
    return out;
  }

  function writeCookie(name, value, maxAge) {
    document.cookie = name + '=' + encodeURIComponent(value) +
      '; Path=/; SameSite=Lax; Max-Age=' + maxAge + secureSuffix();
  }

  /* Домени для видалення: без domain, hostname і всі батьківські суфікси
     (vartis.in.ua → .vartis.in.ua, .in.ua відкине браузер). */
  function cookieDomains() {
    var host = window.location.hostname || '';
    var list = [''];
    if (!host || /^[\d.]+$/.test(host) || host.indexOf('.') === -1) {
      if (host) list.push(host);
      return list;
    }
    var parts = host.split('.');
    for (var i = 0; i <= parts.length - 2; i += 1) {
      var d = parts.slice(i).join('.');
      list.push(d);
      list.push('.' + d);
    }
    return list;
  }

  function deleteCookie(name) {
    var domains = cookieDomains();
    for (var i = 0; i < domains.length; i += 1) {
      var domain = domains[i] ? '; Domain=' + domains[i] : '';
      document.cookie = name + '=; Path=/; Max-Age=0; Expires=Thu, 01 Jan 1970 00:00:00 GMT' +
        domain + '; SameSite=Lax' + secureSuffix();
    }
  }

  function deleteCookiesMatching(test) {
    var names = cookieNames();
    for (var i = 0; i < names.length; i += 1) {
      if (test(names[i])) deleteCookie(names[i]);
    }
  }

  function storageGet(kind, key) {
    try {
      return window[kind].getItem(key) || '';
    } catch (e) {
      return '';
    }
  }

  function storageSet(kind, key, value) {
    try {
      window[kind].setItem(key, value);
    } catch (e) { /* Safari private / квота */ }
  }

  function storageRemove(kind, key) {
    try {
      window[kind].removeItem(key);
    } catch (e) { /* Safari private */ }
  }

  function clean(value) {
    return String(value || '').replace(/[\x00-\x1f\x7f]/g, '').replace(/^\s+|\s+$/g, '').slice(0, MAX_LEN);
  }

  function persist(key, value) {
    var storeKey = PREFIX + key;
    storageSet('sessionStorage', storeKey, value);
    if (marketingGranted()) {
      writeCookie(storeKey, value, MAX_AGE);
      storageSet('localStorage', storeKey, value);
    }
  }

  function capture() {
    var params;
    try {
      params = new URLSearchParams(window.location.search);
    } catch (e) {
      return;
    }
    for (var i = 0; i < KEYS.length; i += 1) {
      var value = clean(params.get(KEYS[i]));
      if (value) persist(KEYS[i], value);
    }
  }

  function read() {
    var out = {};
    var granted = marketingGranted();
    for (var i = 0; i < KEYS.length; i += 1) {
      var storeKey = PREFIX + KEYS[i];
      var value = '';
      if (granted) {
        value = readCookie(storeKey) || storageGet('localStorage', storeKey);
      }
      out[KEYS[i]] = value || storageGet('sessionStorage', storeKey);
    }
    return out;
  }

  function promote() {
    for (var i = 0; i < KEYS.length; i += 1) {
      var storeKey = PREFIX + KEYS[i];
      var value = storageGet('sessionStorage', storeKey);
      if (!value) continue;
      writeCookie(storeKey, value, MAX_AGE);
      storageSet('localStorage', storeKey, value);
    }
  }

  function clearAll() {
    for (var i = 0; i < KEYS.length; i += 1) {
      var storeKey = PREFIX + KEYS[i];
      deleteCookie(storeKey);
      storageRemove('localStorage', storeKey);
      storageRemove('sessionStorage', storeKey);
    }
  }

  window.VartisAttribution = {
    KEYS: KEYS.slice(),
    capture: capture,
    read: read,
    promote: promote,
    clearAll: clearAll,
    readCookie: readCookie,
    deleteCookie: deleteCookie,
    deleteCookiesMatching: deleteCookiesMatching
  };

  capture();
})();
