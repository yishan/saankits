/* Saan Prototype runtime: review bar, annotations, roles, scenarios, themes. */
(function () {
  "use strict";
  var D = JSON.parse(document.getElementById("p-data").textContent);
  var pages = [], actions = {}, reasons = 0;
  var S = { scenario: null, role: null, now: null, data: null, page: null, flash: null, dialog: null,
            content: "demo", review: true, components: false, theme: D.theme };
  var LOCALES = {
    "zh-CN": {
      reviewTag: "评审原型 · 示例数据为虚构",
      designPrefix: " · 按《",
      designSuffix: "》",
      scenario: "场景",
      role: "角色",
      theme: "主题",
      annotations: "标注",
      components: "组件名",
      currentTime: "当前时间",
      contentData: "内容数据",
      contentSwitchTitle: "切换正常演示数据与最坏情况边界数据",
      demoData: "演示数据",
      worstCase: "最坏情况",
      worstCasePrefix: "最坏情况数据：",
      worstCaseDefaultNote: "当前展示高压力边界内容，用于检查换行、截断、空值与滚动布局",
      emptyPages: "当前角色没有可见页面",
      confirm: "确认",
      back: "返回",
      proposal: "建议",
      open: "待确认",
      rule: "规则",
      component: "组件",
      proposalPrefix: "建议 ",
      missingDef: "来源中未找到该编号",
      missingComponent: "规范中没有该组件",
      unimplementedAction: "原型未实现动作：",
      changedFrom: "原值：",
      parenOpen: "（",
      parenClose: "）",
      listSep: "、"
    },
    en: {
      reviewTag: "Review prototype · Sample data is fictional",
      designPrefix: " · Design: ",
      designSuffix: "",
      scenario: "Scenario",
      role: "Role",
      theme: "Theme",
      annotations: "Annotations",
      components: "Components",
      currentTime: "Current time",
      contentData: "Content data",
      contentSwitchTitle: "Switch between normal demo data and worst-case edge data",
      demoData: "Demo data",
      worstCase: "Worst-case",
      worstCasePrefix: "Worst-case data: ",
      worstCaseDefaultNote: "Showing high-stress edge content to check wrapping, truncation, empty values, and scrolling layouts",
      emptyPages: "No pages available for the current role",
      confirm: "Confirm",
      back: "Back",
      proposal: "Proposal",
      open: "Open question",
      rule: "Rule",
      component: "Component",
      proposalPrefix: "Proposal ",
      missingDef: "ID not found in source",
      missingComponent: "Component not found in design profile",
      unimplementedAction: "Action not implemented in prototype: ",
      changedFrom: "Previous: ",
      parenOpen: " (",
      parenClose: ")",
      listSep: ", "
    }
  };
  var rawLang = String(D.language || "zh-CN").trim().replace(/_/g, "-");
  var locale = /^zh(?:-|$)/i.test(rawLang) ? "zh-CN" : "en";
  var L = Object.assign({}, LOCALES[locale], D.labels || {});
  var KIND = { proposal: L.proposal, open: L.open, rule: L.rule, component: L.component };
  var activeBadge = null, dialogOpen = false, dialogTrigger = null;

  function esc(v) {
    return String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function escSel(v) {
    return String(v).replace(/\\/g, "\\\\").replace(/"/g, '\\"');
  }
  function formatTime(date) {
    var opts = { timeZone: D.timezone, dateStyle: "medium", timeStyle: "short" };
    try {
      return new Intl.DateTimeFormat(rawLang || locale, opts).format(date);
    } catch (e) {
      return new Intl.DateTimeFormat(locale, opts).format(date);
    }
  }
  function themeLabel(k, t) {
    var lbl = t && t.label;
    if (typeof lbl === "string") return lbl;
    if (lbl && typeof lbl === "object") {
      return lbl[rawLang] || lbl[locale] || lbl.en || lbl["zh-CN"] || k;
    }
    return k;
  }
  function role() { return D.roles.filter(function (r) { return r.id === S.role; })[0] || D.roles[0]; }
  function visible() {
    return pages.filter(function (p) { return !p.roles || p.roles.indexOf(S.role) >= 0; });
  }
  function hasWorst() { return !!(D.worst_case && D.worst_case.data); }
  function inNav(p) { return p.nav !== false; }
  function captureTrigger(el) {
    if (!el || el === document.body || el === document.documentElement) return null;
    var main = document.getElementById("p-main");
    var info = { el: el, inMain: !!(main && main.contains(el)), selector: null, index: 0 };
    if (info.inMain) {
      var tag = el.tagName.toLowerCase();
      if (el.id) {
        info.selector = "#" + escSel(el.id);
      } else if (el.hasAttribute("data-action")) {
        var sel = tag + '[data-action="' + escSel(el.getAttribute("data-action")) + '"]';
        if (el.hasAttribute("data-id")) sel += '[data-id="' + escSel(el.getAttribute("data-id")) + '"]';
        info.selector = sel;
      } else if (el.hasAttribute("data-go")) {
        info.selector = tag + '[data-go="' + escSel(el.getAttribute("data-go")) + '"]';
      } else {
        info.selector = tag;
      }
      var matches = main.querySelectorAll(info.selector);
      for (var i = 0; i < matches.length; i++) {
        if (matches[i] === el) { info.index = i; break; }
      }
    }
    return info;
  }
  function restoreTrigger(info) {
    if (!info) return;
    if (info.el && info.el.isConnected && typeof info.el.focus === "function") {
      info.el.focus();
      return;
    }
    if (info.inMain && info.selector) {
      var main = document.getElementById("p-main");
      var matches = main ? main.querySelectorAll(info.selector) : [];
      var target = matches[info.index] || matches[0];
      if (target && typeof target.focus === "function") target.focus();
    }
  }
  function ctx() {
    return {
      data: S.data, role: role(), now: S.now, rules: Proto.rules, scenario: S.scenario, content: S.content, esc: esc,
      go: function (id) { S.page = id; },  // keeps a message set in the same action; run() clears old ones
      flash: function (text, opt) { S.flash = Object.assign({ text: text, kind: "ok" }, opt || {}); },
      dialog: function (html) { S.dialog = html; },
      confirm: function (opt, name) { S.dialog = confirmHtml(opt, name); },
      close: function () { S.dialog = null; }
    };
  }
  function attrs(opt) {
    var out = "";
    ["proposal", "open", "rule"].forEach(function (k) { if (opt && opt[k]) out += " data-" + k + '="' + esc(opt[k]) + '"'; });
    return out;
  }
  function confirmHtml(opt, name) {
    var data = opt.data || {};
    var dattrs = Object.keys(data).map(function (k) {
      return " data-" + esc(k.replace(/[A-Z]/g, "-$&").toLowerCase()) + '="' + esc(data[k]) + '"';  // dataset gives back k
    }).join("");
    var changes = (opt.changes || []).map(function (ch) {
      return "<tr><th>" + esc(ch.label) + "</th><td>" + esc(ch.from) + '</td><td aria-hidden="true">→</td><td>' + esc(ch.to) + "</td></tr>";
    }).join("");
    var effects = (opt.effects || []).map(function (ef) {
      ef = typeof ef === "string" ? { text: ef } : ef;
      return "<li" + (ef.open ? ' class="p-pending p-review-only"' : "") + attrs(ef) + ">" + esc(ef.text) + "</li>";
    }).join("");
    var btn = Object.assign({ text: L.confirm }, opt.confirm);
    return '<form class="p-confirm" data-action="' + esc(name) + '"' + dattrs +
      (opt.component ? ' data-component="' + esc(opt.component) + '"' : "") + ">" +
      '<h2 class="p-h"' + attrs(opt) + ">" + esc(opt.title) + "</h2>" + (opt.body || "") +
      (changes ? '<table class="p-table p-changes"><tbody>' + changes + "</tbody></table>" : "") +
      (effects ? '<ul class="p-effects">' + effects + "</ul>" : "") +
      '<div class="p-row"><button class="p-btn ' + (opt.danger ? "danger" : "primary") + '"' + attrs(btn) + ">" + esc(btn.text) + "</button>" +
      '<button type="button" class="p-btn" data-p-close>' + esc(L.back) + "</button></div></form>";
  }
  function applyTheme() {
    var t = D.themes[S.theme] || D.themes[Object.keys(D.themes)[0]];
    ["success"].forEach(function (k) { if (!(k in t)) document.documentElement.style.removeProperty("--" + k); });
    Object.keys(t).forEach(function (k) { if (k !== "label") document.documentElement.style.setProperty("--" + k, t[k]); });
    document.documentElement.style.setProperty("--p-changed-prefix", JSON.stringify(L.changedFrom));
  }
  function option(value, label, current) {
    return '<option value="' + esc(value) + '"' + (value === current ? " selected" : "") + ">" + esc(label) + "</option>";
  }
  function bar() {
    var sc = D.scenarios.map(function (s) {
      return option(s.id, s.label + (s.acceptance && s.acceptance.length ? L.parenOpen + s.acceptance.join(L.listSep) + L.parenClose : ""), S.scenario.id);
    }).join("");
    var ro = D.roles.map(function (r) { return option(r.id, r.label, S.role); }).join("");
    var th = Object.keys(D.themes).map(function (k) { return option(k, themeLabel(k, D.themes[k]), S.theme); }).join("");
    var seg = hasWorst()
      ? '<span class="p-seg" role="group" aria-label="' + esc(L.contentData) + '" title="' + esc(L.contentSwitchTitle) + '">' +
          '<button type="button" data-bar-content="demo" aria-pressed="' + (S.content !== "worst") + '">' + esc(L.demoData) + "</button>" +
          '<button type="button" data-bar-content="worst" aria-pressed="' + (S.content === "worst") + '">' + esc(L.worstCase) + "</button>" +
        "</span>"
      : "";
    var designNote = D.design
      ? esc(L.designPrefix) + esc(D.design.name) + (D.design.version ? " " + esc(D.design.version) : "") + esc(L.designSuffix)
      : "";
    document.getElementById("p-bar").innerHTML =
      '<span class="p-tag-review">' + esc(L.reviewTag) + designNote + "</span>" +
      "<label>" + esc(L.scenario) + ' <select data-bar="scenario">' + sc + "</select></label>" +
      "<label>" + esc(L.role) + ' <select data-bar="role">' + ro + "</select></label>" +
      seg +
      "<label>" + esc(L.theme) + ' <select data-bar="theme">' + th + "</select></label>" +
      '<label><input type="checkbox" data-bar="review"' + (S.review ? " checked" : "") + "> " + esc(L.annotations) + "</label>" +
      (D.design ? '<label><input type="checkbox" data-bar="components"' + (S.components ? " checked" : "") + "> " + esc(L.components) + "</label>" : "") +
      "<span>" + esc(L.currentTime) + " " + esc(formatTime(S.now)) + esc(L.parenOpen) + esc(D.timezone) + esc(L.parenClose) + "</span>";
  }
  function placeBadge(el, b) {
    if (/^(BUTTON|A|INPUT|SELECT|TEXTAREA|LABEL|SUMMARY|IMG|HR|BR)$/.test(el.tagName)) {
      var anchor = el.__badgeAnchor || el;
      anchor.insertAdjacentElement("afterend", b);
      el.__badgeAnchor = b;
    } else {
      el.appendChild(b);
    }
  }
  function decorate(root) {
    ["proposal", "open", "rule"].forEach(function (k) {
      root.querySelectorAll("[data-" + k + "]").forEach(function (el) {
        if (el.tagName === "OPTION") return;
        var done = el.__badged || (el.__badged = {});
        el.getAttribute("data-" + k).split(/\s+/).filter(Boolean).forEach(function (id) {
          if (done[id]) return;  // the same ID as proposal and rule gets one badge
          done[id] = true;
          var b = document.createElement("button");
          b.type = "button";
          b.className = "p-badge " + k;
          b.textContent = (k === "proposal" ? L.proposalPrefix : "") + id;
          b.setAttribute("data-def", id);
          b.setAttribute("data-kind", k);
          b.setAttribute("aria-expanded", "false");
          b.title = KIND[k] + " · " + id + "\n" + (D.defs[id] || L.missingDef);
          placeBadge(el, b);
        });
      });
    });
    root.querySelectorAll("[data-disabled-reason]").forEach(function (el) {
      if (el.__reason || el.tagName === "OPTION") return;  // no span inside a select
      el.__reason = true;
      var s = document.createElement("span");
      s.className = "p-reason";
      s.id = "p-reason-" + (++reasons);
      s.textContent = el.getAttribute("data-disabled-reason");
      el.setAttribute("aria-describedby", s.id);
      (el.__badgeAnchor || el).insertAdjacentElement("afterend", s);
    });
    if (D.design) root.querySelectorAll("[data-component]").forEach(function (el) {
      if (el.__comp || el.tagName === "OPTION") return;
      el.__comp = true;
      var name = el.getAttribute("data-component"), def = Object.prototype.hasOwnProperty.call(D.design.components, name) ? D.design.components[name] : null;
      var b = document.createElement("button");
      b.type = "button";
      b.className = "p-badge component";
      b.textContent = name;
      b.setAttribute("data-component-def", name);
      b.setAttribute("aria-expanded", "false");
      b.title = KIND.component + " · " + name + "\n" + (def ? def.rule || "" : L.missingComponent);
      if (/^(TABLE|UL|OL|SELECT|INPUT|TEXTAREA|IMG|HR|BR)$/.test(el.tagName)) el.insertAdjacentElement("beforebegin", b);
      else if (/^(BUTTON|A|LABEL|SUMMARY)$/.test(el.tagName)) placeBadge(el, b);
      else if (/^(THEAD|TBODY|TR)$/.test(el.tagName)) (el.querySelector("th,td") || el).appendChild(b);
      else if (el.tagName === "FORM") (el.querySelector(".p-h") || el).appendChild(b);
      else el.appendChild(b);
    });
  }
  function closePopover(restoreFocus) {
    var pop = document.getElementById("p-pop");
    var prev = activeBadge;
    pop.hidden = true;
    if (prev) prev.setAttribute("aria-expanded", "false");
    activeBadge = null;
    if (restoreFocus && prev && prev.isConnected) prev.focus();
  }
  function closeDialog() {
    S.dialog = null;
    S.flash = null;
    render();
  }
  function render() {
    closePopover(false);  // its badge is about to be replaced
    applyTheme();
    document.body.classList.toggle("p-review-off", !S.review);
    document.body.classList.toggle("p-components-on", S.components);
    document.body.classList.toggle("p-worst-on", S.content === "worst");
    bar();
    var vis = visible();
    if (!vis.some(function (p) { return p.id === S.page; })) {
      var first = vis.filter(inNav)[0] || vis[0];
      S.page = first ? first.id : null;
    }
    document.getElementById("p-nav").innerHTML = vis.filter(inNav).map(function (p) {
      return '<button data-go="' + esc(p.id) + '"' + (p.id === S.page ? ' aria-current="page"' : "") + attrs(p) + ">" + esc(p.label) + "</button>";
    }).join("");
    var page = vis.filter(function (p) { return p.id === S.page; })[0];
    var worstNote = S.content === "worst" && hasWorst()
      ? '<div class="p-worst-banner p-review-only">' + esc(L.worstCasePrefix) +
          esc(D.worst_case.note || L.worstCaseDefaultNote) + "</div>"
      : "";
    var flash = S.flash ? '<div class="p-flash ' + esc(S.flash.kind) + '"' + attrs(S.flash) + ">" + esc(S.flash.text) + "</div>" : "";
    var html = worstNote + (S.dialog ? "" : flash) + (page ? page.render(ctx()) : '<div class="p-empty">' + esc(L.emptyPages) + "</div>");
    if (S.dialog) html += '<div class="p-dialog"><div role="dialog" aria-modal="true" tabindex="-1">' + flash + S.dialog + "</div></div>";  // keep the message visible above the overlay
    var main = document.getElementById("p-main");
    main.innerHTML = html;
    decorate(document.getElementById("p-nav"));
    decorate(main);
    var wasOpen = dialogOpen;
    dialogOpen = !!S.dialog;
    if (dialogOpen) {
      var dlg = main.querySelector('[role="dialog"]');
      if (dlg) {
        var heading = dlg.querySelector(".p-h");
        if (heading) {
          if (!heading.id) heading.id = "p-dialog-title";
          dlg.setAttribute("aria-labelledby", heading.id);
        }
        if (!wasOpen) {
          var focusable = dlg.querySelector('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
          (focusable || dlg).focus();
        }
      }
    } else if (wasOpen) {
      var trigger = dialogTrigger;
      dialogTrigger = null;
      restoreTrigger(trigger);
    }
  }
  function load(id) {
    var sc = D.scenarios.filter(function (s) { return s.id === id; })[0] || D.scenarios[0];
    S.scenario = sc; S.role = sc.role || D.roles[0].id; S.now = new Date(sc.now || Date.now());
    S.content = "demo";
    S.data = JSON.parse(JSON.stringify(sc.data || {})); S.flash = null; S.dialog = null; dialogTrigger = null;
    if (sc.page) S.page = sc.page;
    render();
  }
  function setContent(mode) {
    if (mode !== "worst" || !hasWorst()) mode = "demo";
    S.content = mode;
    S.data = JSON.parse(JSON.stringify(mode === "worst" ? D.worst_case.data : (S.scenario && S.scenario.data) || {}));
    S.flash = null; S.dialog = null; dialogTrigger = null;
    render();
  }
  function popover(badge) {
    var pop = document.getElementById("p-pop");
    if (activeBadge && activeBadge !== badge) activeBadge.setAttribute("aria-expanded", "false");
    activeBadge = badge;
    badge.setAttribute("aria-expanded", "true");
    var comp = badge.getAttribute("data-component-def");
    if (comp != null) {
      var def = D.design && Object.prototype.hasOwnProperty.call(D.design.components, comp) ? D.design.components[comp] : null;
      pop.innerHTML = "<strong>" + esc(KIND.component + " · " + comp) + "</strong><br>" + esc(def ? def.rule || "" : L.missingComponent);
    } else {
      var id = badge.getAttribute("data-def");
      var kind = badge.getAttribute("data-kind");
      var prefix = kind && KIND[kind] ? KIND[kind] + " · " : "";
      pop.innerHTML = "<strong>" + esc(prefix + id) + "</strong><br>" + esc(D.defs[id] || L.missingDef);
    }
    var margin = 8, gap = 6;
    var vw = document.documentElement.clientWidth || window.innerWidth;
    var vh = document.documentElement.clientHeight || window.innerHeight;
    pop.style.maxWidth = Math.max(0, Math.min(360, vw - margin * 2)) + "px";
    pop.style.visibility = "hidden";
    pop.style.left = margin + "px";
    pop.style.top = margin + "px";
    pop.hidden = false;
    var pr = pop.getBoundingClientRect();
    var r = badge.getBoundingClientRect();
    var left = Math.max(margin, Math.min(r.left, vw - pr.width - margin));
    var belowTop = r.bottom + gap;
    var aboveTop = r.top - pr.height - gap;
    var top;
    if (belowTop + pr.height <= vh - margin) {
      top = belowTop;
    } else if (aboveTop >= margin) {
      top = aboveTop;
    } else {
      top = (vh - r.bottom >= r.top)
        ? Math.max(margin, Math.min(belowTop, vh - pr.height - margin))
        : Math.max(margin, Math.min(aboveTop, vh - pr.height - margin));
    }
    pop.style.left = Math.round(left) + "px";
    pop.style.top = Math.round(top) + "px";
    pop.style.visibility = "";
  }
  function run(name, el, extra) {
    var fn = actions[name];
    if (!fn) { S.flash = { text: L.unimplementedAction + name, kind: "error" }; return render(); }
    var pendingTrigger = !S.dialog ? captureTrigger(el || document.activeElement) : null;
    S.flash = null;  // a new action replaces the previous message
    fn(ctx(), Object.assign({}, el.dataset, extra || {}), el);
    if (S.dialog && !dialogTrigger && pendingTrigger) dialogTrigger = pendingTrigger;
    render();
  }

  document.addEventListener("click", function (e) {
    var pop = document.getElementById("p-pop");
    var badge = e.target.closest(".p-badge");
    if (badge) {
      e.preventDefault();
      e.stopPropagation();
      if (!pop.hidden && activeBadge === badge) { closePopover(false); return; }
      return popover(badge);
    }
    if (!e.target.closest("#p-pop")) closePopover(false);
    var modeBtn = e.target.closest("[data-bar-content]");
    if (modeBtn) { e.preventDefault(); return setContent(modeBtn.getAttribute("data-bar-content")); }
    if (S.dialog && e.target.classList && e.target.classList.contains("p-dialog")) { e.preventDefault(); return closeDialog(); }
    if (e.target.closest("[data-p-close]")) { e.preventDefault(); return closeDialog(); }
    var go = e.target.closest("[data-go]");
    if (go) { S.page = go.getAttribute("data-go"); S.flash = null; S.dialog = null; dialogTrigger = null; return render(); }
    var link = e.target.closest("a[href]");
    if (link && /^\s*(?:javascript|vbscript|data)\s*:/i.test(link.getAttribute("href") || "")) {
      e.preventDefault();
      return;
    }
    var act = e.target.closest("button[data-action], a[data-action]");
    if (act && !act.disabled) { e.preventDefault(); run(act.getAttribute("data-action"), act); }
  });
  document.addEventListener("keydown", function (e) {
    if (e.key !== "Escape") return;
    var pop = document.getElementById("p-pop");
    if (pop && !pop.hidden) {
      e.preventDefault();
      closePopover(true);
    } else if (S.dialog) {
      e.preventDefault();
      closeDialog();
    }
  });
  document.addEventListener("submit", function (e) {
    var form = e.target.closest("form[data-action]");
    if (!form) return;
    e.preventDefault();
    var fields = {};
    new FormData(form).forEach(function (v, k) { fields[k] = v; });
    run(form.getAttribute("data-action"), form, { fields: fields });
  });
  document.addEventListener("change", function (e) {
    var k = e.target.getAttribute("data-bar");
    if (!k) {
      var field = e.target.closest("input[data-action], select[data-action]");
      if (field) run(field.getAttribute("data-action"), field, { value: field.type === "checkbox" ? field.checked : field.value });
      return;
    }
    if (k === "scenario") return load(e.target.value);
    if (k === "role") { S.role = e.target.value; S.flash = null; S.dialog = null; dialogTrigger = null; }
    if (k === "theme") S.theme = e.target.value;
    if (k === "review") S.review = e.target.checked;
    if (k === "components") S.components = e.target.checked;
    render();
  });

  window.Proto = {
    rules: {},
    page: function (id, def) { pages.push(Object.assign({ id: id }, def)); },
    action: function (name, fn) { actions[name] = fn; },
    start: function () { load(D.scenarios[0] && D.scenarios[0].id); },
    esc: esc
  };
})();
