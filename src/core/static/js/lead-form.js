(function () {
  'use strict';

  var NAME_RE = /^[A-Za-zА-Яа-яЁёІіЇїЄєҐґ'ʼ’\-\s]{2,120}$/;
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  var MSG = {
    required: "Поле обовʼязкове для заповнення",
    name: "Імʼя може містити лише літери, пробіл, дефіс або апостроф",
    phone: 'Введіть номер у форматі +380XXXXXXXXX або 0XXXXXXXXX',
    email: 'Введіть коректну електронну пошту',
    message: 'Повідомлення має містити не більше 2000 символів',
    consent: 'Потрібна згода на обробку даних',
  };

  function digitsOnly(value) {
    return String(value || '').replace(/\D/g, '');
  }

  function isUaPhone(value) {
    var d = digitsOnly(value);
    return (d.indexOf('380') === 0 && d.length === 12) ||
      (d.charAt(0) === '0' && d.length === 10);
  }

  function clampPhoneDigits(digits) {
    if (!digits) return '';
    // Локальний 0XXXXXXXXX — макс 10 цифр; інакше UA +380… — макс 12
    if (digits.charAt(0) === '0') return digits.slice(0, 10);
    return digits.slice(0, 12);
  }

  function clampPhoneValue(raw) {
    var value = String(raw || '');
    var digits = '';
    var out = '';
    for (var i = 0; i < value.length; i += 1) {
      var ch = value.charAt(i);
      if (ch >= '0' && ch <= '9') {
        var next = clampPhoneDigits(digits + ch);
        if (next.length === digits.length) continue;
        digits = next;
        out += ch;
        continue;
      }
      if (ch === '+' && out.length === 0) {
        out += ch;
        continue;
      }
      if (ch === ' ' || ch === '-' || ch === '(' || ch === ')') {
        out += ch;
      }
    }
    return out;
  }

  function enforceMessageLimit(input) {
    if (!input || input.getAttribute('data-validate') !== 'message') return;
    if ((input.value || '').length <= 2000) return;
    var start = input.selectionStart;
    input.value = input.value.slice(0, 2000);
    if (typeof start === 'number') {
      try {
        var pos = Math.min(start, 2000);
        input.setSelectionRange(pos, pos);
      } catch (e) { /* iOS Safari */ }
    }
  }

  function enforcePhoneLimit(input) {
    if (!input || input.getAttribute('data-validate') !== 'phone') return;
    var clamped = clampPhoneValue(input.value);
    if (clamped !== input.value) {
      var start = input.selectionStart;
      input.value = clamped;
      if (typeof start === 'number') {
        try {
          var pos = Math.min(start, clamped.length);
          input.setSelectionRange(pos, pos);
        } catch (e) { /* iOS Safari */ }
      }
    }
  }

  function fieldWrap(input) {
    return input.closest('.lead-form__label') ||
      input.closest('.lead-form__consent') ||
      input.parentElement;
  }

  function errorEl(input) {
    var wrap = fieldWrap(input);
    if (!wrap) return null;
    var el = wrap.querySelector('.lead-form__error');
    if (el) return el;
    if (input.getAttribute('data-validate') === 'consent') {
      var form = input.closest('.lead-form');
      return form ? form.querySelector('[data-error-for="consent"]') : null;
    }
    return null;
  }

  function setError(input, message) {
    input.classList.add('is-invalid');
    input.setAttribute('aria-invalid', 'true');
    var el = errorEl(input);
    if (el) el.textContent = message || '';
  }

  function clearError(input) {
    input.classList.remove('is-invalid');
    input.removeAttribute('aria-invalid');
    var el = errorEl(input);
    if (el) el.textContent = '';
  }

  function msgs(input) {
    var form = input.closest ? input.closest('.lead-form') : null;
    if (!form) return MSG;
    return {
      required: form.getAttribute('data-msg-required') || MSG.required,
      name: form.getAttribute('data-msg-name') || MSG.name,
      phone: form.getAttribute('data-msg-phone') || MSG.phone,
      email: form.getAttribute('data-msg-email') || MSG.email,
      message: form.getAttribute('data-msg-message') || MSG.message,
      consent: form.getAttribute('data-msg-consent') || MSG.consent,
    };
  }

  function validateField(input) {
    var type = input.getAttribute('data-validate');
    if (!type) return true;
    var text = msgs(input);

    if (type === 'message') {
      if ((input.value || '').length > 2000) {
        setError(input, text.message);
        return false;
      }
      clearError(input);
      return true;
    }

    if (type === 'consent') {
      if (!input.checked) {
        setError(input, text.consent);
        return false;
      }
      clearError(input);
      return true;
    }

    var value = (input.value || '').trim();
    if (!value) {
      setError(input, text.required);
      return false;
    }

    if (type === 'name') {
      var name = value.replace(/\s+/g, ' ');
      if (name.length < 2 || !NAME_RE.test(name)) {
        setError(input, name.length < 2 ? text.required : text.name);
        return false;
      }
    }

    if (type === 'phone' && !isUaPhone(value)) {
      setError(input, text.phone);
      return false;
    }

    if (type === 'email' && !EMAIL_RE.test(value)) {
      setError(input, text.email);
      return false;
    }

    clearError(input);
    return true;
  }

  function validateForm(form) {
    var ok = true;
    var firstInvalid = null;
    form.querySelectorAll('[data-validate]').forEach(function (input) {
      if (!validateField(input)) {
        ok = false;
        if (!firstInvalid) firstInvalid = input;
      }
    });
    if (firstInvalid) {
      try { firstInvalid.focus(); } catch (e) { /* iOS Safari */ }
    }
    return ok;
  }

  function onSubmit(e) {
    var form = e.target;
    if (!form || !form.classList || !form.classList.contains('lead-form')) return;
    if (!validateForm(form)) {
      e.preventDefault();
      e.stopPropagation();
      if (typeof e.stopImmediatePropagation === 'function') {
        e.stopImmediatePropagation();
      }
      return;
    }
    var btn = form.querySelector('[type="submit"]');
    if (btn) {
      if (btn.getAttribute('aria-busy') === 'true') {
        e.preventDefault();
        e.stopPropagation();
        return;
      }
      btn.setAttribute('aria-busy', 'true');
      btn.disabled = true;
    }
  }

  document.addEventListener('submit', onSubmit, true);

  document.body.addEventListener('htmx:afterRequest', function (e) {
    var form = e.target;
    if (!form || !form.classList || !form.classList.contains('lead-form')) return;
    if (e.detail && e.detail.successful) return;
    var btn = form.querySelector('[type="submit"]');
    if (!btn) return;
    btn.disabled = false;
    btn.removeAttribute('aria-busy');
  });

  document.addEventListener('blur', function (e) {
    var input = e.target;
    if (!input || !input.getAttribute || !input.getAttribute('data-validate')) return;
    if (!input.closest('.lead-form')) return;
    validateField(input);
  }, true);

  document.addEventListener('input', function (e) {
    var input = e.target;
    if (!input || !input.closest || !input.closest('.lead-form')) return;
    if (input.getAttribute('data-validate') === 'phone') {
      enforcePhoneLimit(input);
    }
    if (input.getAttribute('data-validate') === 'message') {
      enforceMessageLimit(input);
    }
    if (!input.classList || !input.classList.contains('is-invalid')) return;
    validateField(input);
  }, true);

  document.addEventListener('paste', function (e) {
    var input = e.target;
    if (!input || !input.closest || !input.closest('.lead-form')) return;
    var kind = input.getAttribute('data-validate');
    if (kind !== 'phone' && kind !== 'message') return;
    window.setTimeout(function () {
      if (kind === 'phone') enforcePhoneLimit(input);
      if (kind === 'message') enforceMessageLimit(input);
      if (input.classList.contains('is-invalid')) validateField(input);
    }, 0);
  }, true);

  document.addEventListener('change', function (e) {
    var input = e.target;
    if (!input || input.getAttribute('data-validate') !== 'consent') return;
    if (!input.closest('.lead-form')) return;
    validateField(input);
  }, true);

  /* --- Приховані поля аналітики (lead_id, client_id, згоди, атрибуція) --- */

  var TRACK_ATTRIBUTION = [
    'gclid', 'gbraid', 'wbraid',
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content'
  ];
  var usedLeadIds = {};
  // Контакти для Enhanced Conversions: ЛИШЕ в памʼяті цього модуля
  // (не localStorage/sessionStorage), видаляються після vartisLeadSubmitted.
  var contactsByLead = {};
  var contactsByForm = {};

  function uuid4() {
    if (window.crypto && typeof window.crypto.randomUUID === 'function') {
      return window.crypto.randomUUID();
    }
    var bytes = new Array(16);
    if (window.crypto && typeof window.crypto.getRandomValues === 'function') {
      var arr = new Uint8Array(16);
      window.crypto.getRandomValues(arr);
      for (var i = 0; i < 16; i += 1) bytes[i] = arr[i];
    } else {
      for (var j = 0; j < 16; j += 1) bytes[j] = Math.floor(Math.random() * 256);
    }
    bytes[6] = (bytes[6] & 0x0f) | 0x40;
    bytes[8] = (bytes[8] & 0x3f) | 0x80;
    var hex = bytes.map(function (b) { return (b + 0x100).toString(16).slice(1); }).join('');
    return hex.slice(0, 8) + '-' + hex.slice(8, 12) + '-' + hex.slice(12, 16) + '-' +
      hex.slice(16, 20) + '-' + hex.slice(20);
  }

  function consentState() {
    var c = window.__vartisConsent || {};
    return {
      analytics: c.analytics || 'none',
      marketing: c.marketing || 'none'
    };
  }

  function gaClientId() {
    var parts = document.cookie ? document.cookie.split(';') : [];
    for (var i = 0; i < parts.length; i += 1) {
      var part = parts[i].replace(/^\s+/, '');
      if (part.indexOf('_ga=') !== 0) continue;
      var pieces = part.slice(4).split('.');
      if (pieces.length >= 4) return pieces.slice(-2).join('.');
      return '';
    }
    return '';
  }

  function setHidden(form, name, value) {
    var input = form.querySelector('input[type="hidden"][name="' + name + '"]');
    if (input) input.value = value == null ? '' : String(value);
  }

  function trackingValues(form) {
    var consent = consentState();
    var leadInput = form.querySelector('input[type="hidden"][name="lead_id"]');
    var leadId = leadInput ? leadInput.value : '';
    if (!leadId || usedLeadIds[leadId]) leadId = uuid4();
    var values = {
      lead_id: leadId,
      client_id: consent.analytics === 'granted' ? gaClientId() : '',
      consent_marketing: consent.marketing,
      consent_analytics: consent.analytics
    };
    var attr = window.VartisAttribution ? window.VartisAttribution.read() : {};
    for (var i = 0; i < TRACK_ATTRIBUTION.length; i += 1) {
      values[TRACK_ATTRIBUTION[i]] = attr[TRACK_ATTRIBUTION[i]] || '';
    }
    return values;
  }

  function fillTracking(form) {
    if (!form || !form.classList || !form.classList.contains('lead-form')) return null;
    var values = trackingValues(form);
    Object.keys(values).forEach(function (name) {
      setHidden(form, name, values[name]);
    });
    return values;
  }

  function fillAll(scope) {
    var root = scope && scope.querySelectorAll ? scope : document;
    if (root.classList && root.classList.contains('lead-form')) fillTracking(root);
    root.querySelectorAll('.lead-form').forEach(fillTracking);
  }

  function rememberContact(form, leadId) {
    if (!leadId) return;
    var email = form.querySelector('[name="email"]');
    var phone = form.querySelector('[name="phone"]');
    var formIdInput = form.querySelector('input[type="hidden"][name="form_id"]');
    var entry = {
      email: email ? email.value : '',
      phone: phone ? phone.value : ''
    };
    contactsByLead[leadId] = entry;
    if (formIdInput && formIdInput.value) contactsByForm[formIdInput.value] = entry;
  }

  function takeContact(leadId, formId) {
    var entry = (leadId && contactsByLead[leadId]) || (formId && contactsByForm[formId]) || null;
    if (leadId) {
      delete contactsByLead[leadId];
      usedLeadIds[leadId] = true;
    }
    if (formId) delete contactsByForm[formId];
    return entry ? { email: entry.email, phone: entry.phone } : null;
  }

  window.VartisLeadForm = {
    fill: fillTracking,
    fillAll: fillAll,
    takeContact: takeContact
  };

  // Перед відправкою (capture: раніше за обробник HTMX на формі).
  document.addEventListener('submit', function (e) {
    var form = e.target;
    if (!form || !form.classList || !form.classList.contains('lead-form')) return;
    if (e.defaultPrevented) return;
    var values = fillTracking(form);
    if (values) rememberContact(form, values.lead_id);
  }, true);

  document.body.addEventListener('htmx:configRequest', function (e) {
    var form = e.detail && e.detail.elt;
    if (!form || !form.classList || !form.classList.contains('lead-form')) return;
    // Ідемпотентно: наявний невикористаний lead_id зберігається.
    var values = fillTracking(form);
    var params = e.detail.parameters;
    if (params) {
      Object.keys(values).forEach(function (name) {
        try {
          if (typeof params.set === 'function') {
            params.set(name, values[name]);
          } else {
            params[name] = values[name];
          }
        } catch (err) { /* noop */ }
      });
    }
    if (!contactsByLead[values.lead_id]) rememberContact(form, values.lead_id);
  });

  document.body.addEventListener('htmx:afterSwap', function (e) {
    fillAll(e.target);
  });
  document.body.addEventListener('htmx:load', function (e) {
    fillAll(e.target);
  });
  document.addEventListener('vartisConsentChanged', function () {
    fillAll(document);
  });
  document.addEventListener('vartisLeadSubmitted', function (e) {
    var id = e && e.detail ? e.detail.lead_id : '';
    if (id) usedLeadIds[id] = true;
  });
  // Модалку main.js відновлює через innerHTML без htmx:afterSwap.
  document.addEventListener('click', function (e) {
    var opener = e.target && e.target.closest ? e.target.closest('[data-action="open-form"]') : null;
    if (!opener) return;
    window.setTimeout(function () {
      var panel = document.getElementById('modal-panel');
      if (panel) fillAll(panel);
    }, 0);
  });

  fillAll(document);
})();
