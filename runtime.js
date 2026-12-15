/* Minimal runtime for the exported Design Component page. */
(function () {
  'use strict';
  function get(scope, path) {
    path = path.trim();
    if (path === 'true') return true;
    if (path === 'false') return false;
    var parts = path.split('.');
    var v;
    for (var i = scope.length - 1; i >= 0; i--) {
      if (scope[i] && Object.prototype.hasOwnProperty.call(scope[i], parts[0])) { v = scope[i][parts[0]]; break; }
    }
    for (var j = 1; j < parts.length && v != null; j++) v = v[parts[j]];
    return v;
  }
  var HOLE = /\{\{([^}]+)\}\}/g;
  var WHOLE = /^\s*\{\{([^}]+)\}\}\s*$/;
  function interp(str, scope) {
    return str.replace(HOLE, function (_, p) { var v = get(scope, p); return v == null ? '' : String(v); });
  }
  function truthy(v) { return !(v === false || v == null || v === '' || v === 'false' || v === 0); }

  function build(node, scope, out) {
    if (node.nodeType === 3) { out.appendChild(document.createTextNode(interp(node.nodeValue, scope))); return; }
    if (node.nodeType !== 1) return;
    var tag = node.tagName.toLowerCase();
    if (tag === 'template' && node.hasAttribute('data-if')) {
      var m = WHOLE.exec(node.getAttribute('data-if') || '');
      if (truthy(m ? get(scope, m[1]) : node.getAttribute('data-if'))) buildChildren(node.content, scope, out);
      return;
    }
    if (tag === 'template' && node.hasAttribute('data-for')) {
      var lm = WHOLE.exec(node.getAttribute('data-for') || '');
      var list = lm ? get(scope, lm[1]) : null;
      var as = node.getAttribute('data-as') || 'item';
      (list || []).forEach(function (item, idx) {
        var s = {}; s[as] = item; s.$index = idx;
        buildChildren(node.content, scope.concat([s]), out);
      });
      return;
    }
    var el = document.createElementNS(node.namespaceURI, node.localName);
    var valueToSet = null;
    for (var i = 0; i < node.attributes.length; i++) {
      var a = node.attributes[i], name = a.name, val = a.value;
      if (/^hint-/.test(name)) continue;
      if (/^on[a-z]/i.test(name)) {
        var hm = WHOLE.exec(val);
        var fn = hm ? get(scope, hm[1]) : null;
        if (typeof fn === 'function') el.addEventListener(name.slice(2).toLowerCase(), fn);
        continue;
      }
      var v = interp(val, scope);
      if (name === 'value' && /^(input|textarea|select)$/.test(tag)) { valueToSet = v; if (tag === 'select') continue; }
      el.setAttribute(name, v);
    }
    buildChildren(node.content || node, scope, el);
    if (valueToSet !== null) el.value = valueToSet;
    out.appendChild(el);
  }
  function buildChildren(node, scope, out) {
    for (var c = node.firstChild; c; c = c.nextSibling) build(c, scope, out);
  }

  window.DCLogic = function () {};
  window.DCLogic.prototype.setState = function (patch) {
    this.state = Object.assign({}, this.state || {}, patch);
    if (patch && patch.lang) { try { localStorage.setItem('ws_lang', patch.lang); } catch (e) {} document.documentElement.lang = patch.lang; }
    window.__dcRender();
  };

  window.__dcMount = function (Component, props) {
    var tpl = document.getElementById('dc-template');
    var root = document.getElementById('dc-root');
    var comp = new Component();
    comp.props = props; comp.state = {};
    window.__dcRender = function () {
      var act = document.activeElement, id = act && act.id, sel = null;
      try { if (id && act.selectionStart != null) sel = [act.selectionStart, act.selectionEnd]; } catch (e) {}
      var frag = document.createDocumentFragment();
      buildChildren(tpl.content, [comp.renderVals()], frag);
      root.replaceChildren(frag);
      if (id) { var n = document.getElementById(id); if (n) { n.focus({ preventScroll: true }); if (sel) try { n.setSelectionRange(sel[0], sel[1]); } catch (e) {} } }
    };
    window.__dcRender();
    if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t) setTimeout(function () { t.scrollIntoView(); }, 50); }
  };
})();
