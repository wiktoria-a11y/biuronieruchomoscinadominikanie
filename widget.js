/* Boton flotante "Contactanos": arriba a la derecha en todas las paginas.
   Lo anade a cada pagina .github/seo/seo.py al publicar. */
(function () {
  'use strict';
  if (window.__wsWidget) return;
  window.__wsWidget = true;
  var PHONE = '18294202925', PHONE_TX = '+1 829-420-2925', MAIL = 'wiktoria@bluecaribbeanproperties.com';
  var VILLA = /^\/villa-altamar\//.test(location.pathname) || /\/villa-altamar\//.test(location.pathname);

  var T = {
    es: { cta: 'Contáctanos', close: 'Cerrar', h: 'Hablemos de tu próxima propiedad', hv: '¿Hablamos hoy o mañana?', name: 'Nombre', int: 'Me interesa', msg: 'Mensaje',
      opts: ['Comprar una propiedad lista', 'Invertir en un proyecto en construcción', 'Vender mi propiedad'],
      wa: 'Enviar por WhatsApp', mail: 'Enviar por correo', hello: 'Hola Wiktoria, soy', sint: 'Me interesa:', subj: 'Consulta desde la página web',
      phone: 'Teléfono o WhatsApp', email: 'Correo (opcional)', msgo: 'Mensaje (opcional)', day: '¿Qué día te llamamos?', days: ['Hoy', 'Mañana'], hour: '¿A qué hora?',
      hours: ['A cualquier hora', 'Por la mañana', 'Por la tarde', 'Por la noche'], err: 'Escribe tu nombre y un teléfono.', vhi: 'Hola Wiktoria, me interesa Villa Altamar, en Cap Cana.' },
    en: { cta: 'Contact us', close: 'Close', h: 'Let’s talk about your next property', hv: 'Shall we talk today or tomorrow?', name: 'Name', int: 'I’m interested in', msg: 'Message',
      opts: ['Buying a ready property', 'Investing in a project under construction', 'Selling my property'],
      wa: 'Send by WhatsApp', mail: 'Send by email', hello: 'Hi Wiktoria, my name is', sint: 'I’m interested in:', subj: 'Enquiry from the website',
      phone: 'Phone or WhatsApp', email: 'Email (optional)', msgo: 'Message (optional)', day: 'What day should we call?', days: ['Today', 'Tomorrow'], hour: 'What time?',
      hours: ['Any time', 'In the morning', 'In the afternoon', 'In the evening'], err: 'Please enter your name and a phone number.', vhi: 'Hi Wiktoria, I’m interested in Villa Altamar, in Cap Cana.' },
    pl: { cta: 'Skontaktuj się', close: 'Zamknij', h: 'Porozmawiajmy o Twojej nieruchomości', hv: 'Porozmawiamy dziś czy jutro?', name: 'Imię', int: 'Interesuje mnie', msg: 'Wiadomość',
      opts: ['Zakup gotowej nieruchomości', 'Inwestycja w trakcie budowy', 'Sprzedaż mojej nieruchomości'],
      wa: 'Wyślij przez WhatsApp', mail: 'Wyślij e-mailem', hello: 'Dzień dobry, nazywam się', sint: 'Interesuje mnie:', subj: 'Zapytanie ze strony internetowej',
      phone: 'Telefon lub WhatsApp', email: 'E-mail (opcjonalnie)', msgo: 'Wiadomość (opcjonalnie)', day: 'Kiedy możemy zadzwonić?', days: ['Dzisiaj', 'Jutro'], hour: 'O jakiej porze?',
      hours: ['O dowolnej porze', 'Rano', 'Po południu', 'Wieczorem'], err: 'Podaj imię i numer telefonu.', vhi: 'Dzień dobry, interesuje mnie Villa Altamar w Cap Cana.' },
    ru: { cta: 'Связаться', close: 'Закрыть', hv: 'Поговорим сегодня или завтра?', name: 'Имя', wa: 'Отправить в WhatsApp', mail: 'Отправить по почте',
      phone: 'Телефон или WhatsApp', email: 'Эл. почта (необязательно)', msgo: 'Сообщение (необязательно)', day: 'Когда вам позвонить?', days: ['Сегодня', 'Завтра'], hour: 'В какое время?',
      hours: ['В любое время', 'Утром', 'Днём, после обеда', 'Вечером'], err: 'Укажите имя и номер телефона.', vhi: 'Здравствуйте! Меня интересует Villa Altamar в Кап-Кане.' },
    fr: { cta: 'Contactez-nous', close: 'Fermer', hv: 'On se parle aujourd’hui ou demain ?', name: 'Nom', wa: 'Envoyer par WhatsApp', mail: 'Envoyer par e-mail',
      phone: 'Téléphone ou WhatsApp', email: 'E-mail (facultatif)', msgo: 'Message (facultatif)', day: 'Quel jour vous appeler ?', days: ['Aujourd’hui', 'Demain'], hour: 'À quel moment ?',
      hours: ['À tout moment', 'Le matin', 'L’après-midi', 'Le soir'], err: 'Indiquez votre nom et un numéro de téléphone.', vhi: 'Bonjour Wiktoria, je suis intéressé(e) par la Villa Altamar, à Cap Cana.' }
  };
  function lang() {
    var l = (document.documentElement.lang || 'pl').slice(0, 2);
    return T[l] && (VILLA || T[l].h) ? l : 'pl';
  }

  var WA = '<svg width="22" height="22" viewBox="0 0 32 32" aria-hidden="true"><path fill="#25D366" d="M16 2.5C8.5 2.5 2.5 8.4 2.5 15.7c0 2.6.8 5.1 2.2 7.2L2.5 29.5l6.9-2.2c2 1.1 4.3 1.7 6.6 1.7 7.5 0 13.5-5.9 13.5-13.3S23.5 2.5 16 2.5z"/><path fill="#fff" d="M22.6 19.2c-.3-.2-2-1-2.3-1.1-.3-.1-.6-.2-.8.2-.2.3-.9 1.1-1.1 1.4-.2.2-.4.3-.8.1-.3-.2-1.4-.5-2.7-1.7-1-.9-1.7-2-1.9-2.3-.2-.3 0-.5.1-.7l.6-.7c.2-.2.2-.4.3-.6.1-.2 0-.5 0-.6l-1-2.6c-.3-.7-.6-.6-.8-.6h-.7c-.2 0-.6.1-.9.4-.3.3-1.2 1.2-1.2 2.9s1.3 3.4 1.4 3.6c.2.2 2.5 3.8 6 5.3 2.9 1.2 3.5 1 4.1.9.6-.1 2-.8 2.3-1.6.3-.8.3-1.5.2-1.6-.1-.2-.3-.3-.6-.4z"/></svg>';
  var ML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="1.5"/><path d="M3.5 6l8.5 7 8.5-7"/></svg>';

  var css = ':host{all:initial}*{box-sizing:border-box}[hidden]{display:none!important}' +
    '.b,.p{position:fixed;right:max(16px,env(safe-area-inset-right,0px));z-index:2147483000;font-family:Inter,Montserrat,Archivo,Onest,system-ui,sans-serif}' +
    '.b{display:inline-flex;align-items:center;gap:9px;min-height:46px;padding:0 18px 0 13px;border:1px solid #fff;border-radius:999px;background:' + (VILLA ? '#3cc0c9' : '#c9b98f') + ';color:#0b2545;font-size:15px;font-weight:600;line-height:1;cursor:pointer;box-shadow:0 8px 24px rgba(4,18,31,.38);white-space:nowrap}' +
    '.b:hover{filter:brightness(1.07)}' +
    '.p{width:380px;max-width:calc(100vw - 32px);overflow:auto;overscroll-behavior:contain;padding:22px 24px 24px;background:' + (VILLA ? '#1e2023' : '#0b2545') + ';color:#fff;border:1px solid rgba(255,255,255,.28);box-shadow:0 24px 60px rgba(4,18,31,.5);display:grid;gap:15px}' +
    '.t{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}' +
    'h2{margin:0;font:500 26px/1.15 ' + (VILLA ? 'Archivo,Onest,sans-serif' : '"Cormorant Garamond",Georgia,serif') + '}' + (VILLA ? 'h2{font-size:22px}.p{gap:11px;padding-top:18px;padding-bottom:18px}form{gap:10px}.s{min-height:46px}' : '') +
    '.x{flex:none;width:44px;height:44px;margin:-9px -12px 0 0;border:0;background:none;color:#fff;font-size:28px;line-height:1;cursor:pointer}' +
    '.d{display:grid;gap:2px;font-size:14px;line-height:1.5}.d b{font-size:15px}.d a{color:' + (VILLA ? '#7fdde3' : '#e2d5b0') + ';overflow-wrap:anywhere;display:inline-block;padding:4px 0}' +
    'form{display:grid;gap:13px}label{display:grid;gap:5px;font-size:14px;color:' + (VILLA ? '#d5d7d9' : '#e2d5b0') + '}' +
    'input,select,textarea{width:100%;min-height:46px;padding:10px 12px;font:400 16px/1.35 inherit;font-family:inherit;color:#fff;background:' + (VILLA ? '#2a2d31' : '#12305a') + ';border:1px solid #7d93b0;border-radius:0}textarea{resize:vertical;display:block}' +
    '.two{display:grid;grid-template-columns:1fr 1fr;gap:12px;align-items:end}.two label{min-width:0}' +
    '.s{display:flex;align-items:center;justify-content:center;gap:11px;min-height:50px;padding:8px 16px;font-size:15px;font-weight:600;text-decoration:none;text-align:center;border:1px solid #fff;background:#fff;color:#0b2545}.s svg{flex:none}.s.o{background:none;color:#fff;border-color:' + (VILLA ? '#3cc0c9' : '#c9b98f') + '}' +
    '.e{margin:0;font-size:15px;color:#ffc2b5}' +
    ':focus-visible{outline:3px solid ' + (VILLA ? '#fff' : '#fff') + ';outline-offset:2px}.b:focus-visible{outline-color:#0b2545;box-shadow:0 0 0 6px #fff}' +
    '@media(max-width:600px){.b{min-height:44px;font-size:14px;padding:0 14px 0 10px;gap:7px;right:12px}.p{right:12px;max-width:none;width:calc(100vw - 24px);padding:18px 18px 20px}}' +
    '@media(max-height:760px){.p{gap:10px;padding-top:14px;padding-bottom:14px}form{gap:9px}h2{font-size:22px}input,select,textarea,.s{min-height:42px}.d a{padding:1px 0}}' +
    '@media print{.b,.p{display:none}}';

  var host = document.createElement('div');
  host.id = 'ws-widget';
  var root = host.attachShadow({ mode: 'open' });
  root.innerHTML = '<style>' + css + '</style>' +
    '<button class="b" type="button" aria-expanded="false" aria-controls="p">' + WA + '<span id="cta"></span></button>' +
    '<div class="p" id="p" role="dialog" aria-labelledby="h" hidden></div>';
  var btn = root.querySelector('.b'), panel = root.querySelector('.p'), open = false, L = '';
  function q(s) { return root.querySelector(s); }
  function val(n) { var e = q('#' + n); return e ? e.value.trim() : ''; }
  function options(a) { return a.map(function (x, i) { return '<option value="' + i + '">' + x + '</option>'; }).join(''); }

  function draw() {
    var l = lang();
    if (l === L) return;
    var keep = {};
    [].forEach.call(panel.querySelectorAll('input,select,textarea'), function (e) { keep[e.id] = e.value; });
    L = l;
    var t = T[l];
    host.lang = l;
    q('#cta').textContent = t.cta;
    panel.innerHTML = '<div class="t"><h2 id="h">' + (VILLA ? t.hv : t.h) + '</h2><button class="x" type="button" aria-label="' + t.close + '">×</button></div>' +
      '<div class="d"><b>Wiktoria Seipolt</b><span>WhatsApp: <a href="https://wa.me/' + PHONE + '" target="_blank" rel="noopener">' + PHONE_TX + '</a></span><a href="mailto:' + MAIL + '">' + MAIL + '</a></div>' +
      '<form novalidate><label>' + t.name + '<input id="n" type="text" autocomplete="name"></label>' +
      (VILLA
        ? '<div class="two"><label>' + t.phone + '<input id="t" type="tel" inputmode="tel" autocomplete="tel"></label><label>' + t.email + '<input id="e" type="email" autocomplete="email"></label></div>' +
          '<div class="two"><label>' + t.day + '<select id="d">' + options(t.days) + '</select></label><label>' + t.hour + '<select id="o">' + options(t.hours) + '</select></label></div>' +
          '<label>' + t.msgo + '<textarea id="m" rows="1"></textarea></label><p class="e" role="alert" hidden>' + t.err + '</p>'
        : '<label>' + t.int + '<select id="i">' + options(t.opts) + '</select></label><label>' + t.msg + '<textarea id="m" rows="3"></textarea></label>') +
      '<a class="s" id="w" target="_blank" rel="noopener">' + WA + '<span>' + t.wa + '</span></a><a class="s o" id="g" target="_blank" rel="noopener">' + ML + '<span>' + t.mail + '</span></a></form>';
    Object.keys(keep).forEach(function (k) { var e = q('#' + k); if (e) e.value = keep[k]; });
    q('.x').onclick = function () { show(false); };
    q('form').oninput = links;
    q('form').onsubmit = function (e) { e.preventDefault(); q('#w').click(); };
    [q('#w'), q('#g')].forEach(function (a) {
      a.onclick = function (e) {
        links();
        if (VILLA && !ok()) { e.preventDefault(); q('.e').hidden = false; (val('n').length > 1 ? q('#t') : q('#n')).focus(); }
      };
    });
    links();
  }
  function ok() { return val('n').length > 1 && (val('t').match(/\d/g) || []).length >= 7; }
  function links() {
    var t = T[L], n = val('n'), m = val('m'), tx, sj;
    if (VILLA) {
      tx = [t.vhi, t.name + ': ' + n, t.phone + ': ' + val('t'), val('e') && 'Email: ' + val('e'),
        t.day + ' ' + t.days[+q('#d').value] + ', ' + t.hours[+q('#o').value].toLowerCase(), m].filter(Boolean).join('\n');
      sj = 'Villa Altamar: ' + n;
      if (ok()) q('.e').hidden = true;
    } else {
      tx = ((n ? t.hello + ' ' + n + '. ' : '') + t.sint + ' ' + t.opts[+q('#i').value] + '. ' + m).trim();
      sj = t.subj + (n ? ' – ' + n : '');
    }
    q('#w').href = 'https://wa.me/' + PHONE + '?text=' + encodeURIComponent(tx);
    q('#g').href = 'mailto:' + MAIL + '?subject=' + encodeURIComponent(sj) + '&body=' + encodeURIComponent(tx);
  }
  function show(v) {
    open = v;
    panel.hidden = !v;
    btn.setAttribute('aria-expanded', String(v));
    place();
    if (v) { panel.scrollTop = 0; if (matchMedia('(hover:hover)').matches) q('#n').focus({ preventScroll: true }); else q('.x').focus({ preventScroll: true }); } else btn.focus({ preventScroll: true });
  }

  /* se coloca justo debajo de la cabecera y sube cuando esta desaparece */
  function place() {
    var h = document.querySelector(VILLA ? 'body > nav' : 'header'), y = 12;
    if (h) y = Math.max(12, h.getBoundingClientRect().bottom + 12);
    y = Math.min(y, Math.max(180, innerHeight * .45));
    btn.style.top = y + 'px';
    var py = y + btn.offsetHeight + 8;
    /* si no cabe debajo del boton, el panel sube hasta arriba */
    if (open) { panel.style.maxHeight = 'none'; if (panel.offsetHeight > innerHeight - py - 8) py = 8; }
    panel.style.top = py + 'px';
    panel.style.maxHeight = (innerHeight - py - 8) + 'px';
  }
  var tick = false;
  function later() { if (!tick) { tick = true; requestAnimationFrame(function () { tick = false; place(); }); } }

  btn.onclick = function () { show(!open); };
  root.addEventListener('keydown', function (e) { if (e.key === 'Escape' && open) show(false); });
  document.addEventListener('pointerdown', function (e) { if (open && e.composedPath().indexOf(host) < 0) { open = false; panel.hidden = true; btn.setAttribute('aria-expanded', 'false'); } });
  addEventListener('scroll', later, { passive: true });
  addEventListener('resize', later);
  addEventListener('load', later);
  document.body.appendChild(host);
  draw();
  place();
  new MutationObserver(function () { draw(); later(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['lang'] });
})();
