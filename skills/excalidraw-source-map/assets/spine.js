/* spine.js — 执行链路 1.2：简化版主线 + 支线页签（div.spine）
 * 由 scripts/render_spine.py 内联进输出片段（script#spine-js），页面不要手写拷贝。
 *
 * 行为：
 *   1. 顶部页签栏：静态「主要流程」按钮 + 点开的支线页签；页签点击统一在 .spine-bar 上委托，
 *      静态按钮也必须走这条委托（逐个绑监听的写法会漏掉它，点开后切不回主要流程）。
 *   2. 点 a.xref（带下划线的名字）→ 首次 open(id)：新建页签 + 面板并激活；已开则只激活。
 *      Ctrl + 右键（contextmenu 且 ctrlKey）同样打开；未按 Ctrl 的右键不拦截；Enter / Space 可达。
 *   3. × 关闭：删面板、删页签、清 opened；只有关的是当前激活页签才回落「主要流程」。
 *   4. activate(id)：切换 .active 与 aria-selected，并把激活页签滚进页签栏可视区。
 *   5. 页面里每个 .spine 各自初始化，支线数据在各自根内的 .spine-data（application/json）。
 */
(function () {
  "use strict";

  function init(root) {
    var dataEl = root.querySelector(".spine-data");
    if (!dataEl) return;
    var data;
    try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }
    var bar = root.querySelector(".spine-bar");
    var hint = bar.querySelector(".spine-hint");
    var body = root.querySelector(".spine-body");
    if (!bar || !body) return;
    var opened = {};

    function activate(id) {
      var tabs = bar.querySelectorAll(".spine-tab");
      var act = null;
      for (var i = 0; i < tabs.length; i++) {
        var on = tabs[i].getAttribute("data-pane") === id;
        tabs[i].classList.toggle("active", on);
        tabs[i].setAttribute("aria-selected", on ? "true" : "false");
        if (on) act = tabs[i];
      }
      if (act) {
        var br = bar.getBoundingClientRect(), tr = act.getBoundingClientRect();
        if (tr.left < br.left + 8) bar.scrollLeft -= br.left + 8 - tr.left;
        else if (tr.right > br.right - 8) bar.scrollLeft += tr.right - br.right + 8;
      }
      var panes = body.querySelectorAll(".spine-pane");
      for (var j = 0; j < panes.length; j++) {
        panes[j].classList.toggle("active", panes[j].getAttribute("data-pane") === id);
      }
    }

    function closeTab(id, ev) {
      if (ev) { ev.stopPropagation(); ev.preventDefault(); }
      var pane = body.querySelector('.spine-pane[data-pane="' + id + '"]');
      var tab = bar.querySelector('.spine-tab[data-pane="' + id + '"]');
      var wasActive = (pane && pane.classList.contains("active")) || (tab && tab.classList.contains("active"));
      if (pane) pane.remove();
      if (tab) tab.remove();
      delete opened[id];
      if (wasActive) activate("main");
    }

    function open(id) {
      if (id === "main") { activate("main"); return; }
      var b = data[id];
      if (!b) return;
      if (!opened[id]) {
        opened[id] = true;
        var tab = document.createElement("button");
        tab.type = "button";
        tab.className = "spine-tab branch";
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-selected", "false");
        tab.setAttribute("data-pane", id);
        tab.title = (b.file || "") + (b.range ? " · " + b.range : "");
        var label = document.createElement("span");
        label.textContent = b.title || id;
        var x = document.createElement("span");
        x.className = "x";
        x.textContent = "×";
        x.title = "关闭";
        x.setAttribute("role", "button");
        x.setAttribute("aria-label", "关闭 " + (b.title || id));
        x.addEventListener("click", function (ev) { closeTab(id, ev); });
        tab.appendChild(label);
        tab.appendChild(x);
        bar.insertBefore(tab, hint);
        var pane = document.createElement("section");
        pane.className = "spine-pane";
        pane.setAttribute("role", "tabpanel");
        pane.setAttribute("data-pane", id);
        pane.setAttribute("aria-label", b.title || id);
        pane.innerHTML = b.html;
        body.appendChild(pane);
      }
      activate(id);
    }

    /* 页签点击：事件委托，静态「主要流程」与动态支线页签共用（× 由 closeTab 自己处理） */
    bar.addEventListener("click", function (ev) {
      var t = ev.target && ev.target.closest ? ev.target.closest(".spine-tab") : null;
      if (!t || !bar.contains(t)) return;
      if (ev.target.closest(".x")) return;
      var id = t.getAttribute("data-pane");
      if (id) activate(id);
    });

    function ref(ev) {
      var t = ev.target;
      var el = t && t.closest ? t.closest("a.xref[data-fn]") : null;
      return el && root.contains(el) ? el : null;
    }

    root.addEventListener("click", function (ev) {
      var a = ref(ev);
      if (!a) return;
      ev.preventDefault();
      open(a.getAttribute("data-fn"));
    });
    root.addEventListener("contextmenu", function (ev) {
      if (!ev.ctrlKey) return;
      var a = ref(ev);
      if (!a) return;
      ev.preventDefault();
      open(a.getAttribute("data-fn"));
    });
    root.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter" && ev.key !== " ") return;
      var a = ref(ev);
      if (!a) return;
      ev.preventDefault();
      open(a.getAttribute("data-fn"));
    });
  }

  function boot() {
    var roots = document.querySelectorAll(".spine");
    for (var i = 0; i < roots.length; i++) init(roots[i]);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
