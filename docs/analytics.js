/* Optional Google Analytics 4, loaded only after the visitor accepts.
   Does nothing (no banner, no network call) until window.FX_GA or window.CBK_GA holds a Measurement ID like G-XXXXXXXXXX. */
(function () {
  'use strict';
  var ID = window.FX_GA || window.CBK_GA || '', KEY = 'fx-analytics-consent';
  window.fxTrack = function () {};                       // safe no-op for app.js
  if (!/^G-[A-Z0-9]{6,}$/.test(ID)) return;

  var loaded = false;
  var read = function () { try { return localStorage.getItem(KEY); } catch (e) { return null; } };
  var write = function (v) { try { localStorage.setItem(KEY, v); } catch (e) {} };

  function start() {
    window['ga-disable-' + ID] = false;
    if (loaded) return; loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    gtag('js', new Date());
    gtag('config', ID, { allow_google_signals: false, allow_ad_personalization_signals: false });
    var s = document.createElement('script');
    s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(ID);
    document.head.appendChild(s);
    window.fxTrack = function (name, params) { try { window.gtag('event', name, params || {}); } catch (e) {} };
  }
  function stop() {                                      // decline, or withdraw an earlier accept
    window['ga-disable-' + ID] = true; window.fxTrack = function () {};
    document.cookie.split(';').forEach(function (c) {
      var n = c.split('=')[0].trim();
      if (n === '_ga' || n.indexOf('_ga_') === 0) {
        document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/';
        document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; domain=' + location.hostname;
      }
    });
  }

  var box = null;
  function banner() {
    if (box) { box.hidden = false; return; }
    box = document.createElement('div'); box.className = 'consent'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Analytics notice');
    var p = document.createElement('p');
    p.textContent = 'This dashboard uses Google Analytics to count visits: your approximate location (from your IP address), device, pages used and time on site. It sets cookies. No names or emails are collected. You can change your choice at any time from the footer.';
    var yes = document.createElement('button'); yes.type = 'button'; yes.className = 'primary'; yes.textContent = 'Accept';
    var no = document.createElement('button'); no.type = 'button'; no.className = 'ghost'; no.textContent = 'Decline';
    yes.onclick = function () { write('yes'); box.hidden = true; start(); };
    no.onclick = function () { write('no'); box.hidden = true; stop(); };
    var row = document.createElement('div'); row.className = 'consent-btns'; row.append(yes, no);
    box.append(p, row); document.body.append(box);
  }

  function init() {
    var link = document.getElementById('privacy-link');
    if (link) { link.hidden = false; link.onclick = function (e) { e.preventDefault(); banner(); }; }
    var c = read();
    if (c === 'yes') start(); else if (c === 'no') stop(); else banner();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
