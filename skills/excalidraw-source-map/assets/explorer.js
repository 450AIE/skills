/* explorer.js — 左选右看查看器（div.explorer）
 * 由 scripts/render_explorer.py 内联进输出片段（script#explorer-js），页面不要手写拷贝。
 *
 * 行为：
 *   1. 每个 .explorer 独立初始化：读各自根内的 .ex-data（application/json）里的 nodes / scenes / default。
 *   2. 点左侧 .ex-item[data-node]：该条高亮 + aria-pressed，清掉场景按钮高亮，右侧 .ex-detail 换成它的 html。
 *   3. 点顶部 .ex-scene[data-scene]：选中 scene.target 那一条（左侧高亮），场景按钮高亮，
 *      右侧在 .ex-sum 之后插一条 .ex-trig 场景说明。
 *   4. 渲染完再把选中项滚进左栏视野：右栏变高变矮会改左栏的可视高度，所以要 rAF 再滚一次。
 *   5. 左条目 / 场景按钮都是原生 <button type="button">，Tab / Enter / Space 天然可达。
 *   6. 不依赖外部库；脚本晚于 DOM 时立即初始化，否则等 DOMContentLoaded。
 */
(function () {
  "use strict";

  function init(root) {
    var dataEl = root.querySelector(".ex-data");
    if (!dataEl) return;
    var data;
    try { data = JSON.parse(dataEl.textContent); } catch (e) { return; }
    var detail = root.querySelector(".ex-detail");
    var side = root.querySelector(".ex-side-in");
    if (!detail || !side || !data.nodes) return;

    var nodes = Array.prototype.slice.call(root.querySelectorAll(".ex-item[data-node]"));
    var chips = Array.prototype.slice.call(root.querySelectorAll(".ex-scene[data-scene]"));

    function reveal(n) {
      var top = n.offsetTop, bot = top + n.offsetHeight;
      if (top < side.scrollTop + 2) side.scrollTop = Math.max(0, top - 6);
      else if (bot > side.scrollTop + side.clientHeight - 2) side.scrollTop = bot - side.clientHeight + 6;
    }

    function pick(id, sceneId) {
      var node = data.nodes[id];
      if (!node) return;
      nodes.forEach(function (n) {
        var on = n.getAttribute("data-node") === id;
        n.classList.toggle("on", on);
        n.setAttribute("aria-pressed", on ? "true" : "false");
      });
      chips.forEach(function (c) {
        var on = sceneId !== null && c.getAttribute("data-scene") === sceneId;
        c.classList.toggle("on", on);
        c.setAttribute("aria-pressed", on ? "true" : "false");
      });
      detail.innerHTML = node.html;
      if (sceneId !== null) {
        var sc = data.scenes && data.scenes[sceneId];
        if (sc && sc.say) {
          // 场景说明挂在摘要之后、字段表 / 代码之前；没有摘要就放最前
          var sum = detail.querySelector(".ex-sum");
          if (sum && sum.parentNode === detail) {
            sum.insertAdjacentHTML("afterend", '<div class="ex-trig">' + sc.say + "</div>");
          } else {
            detail.insertAdjacentHTML("afterbegin", '<div class="ex-trig">' + sc.say + "</div>");
          }
        }
      }
      // 先渲染（右栏变高变矮会改左栏可视高度），再把选中项滚进视野
      var target = null;
      nodes.forEach(function (n) { if (n.getAttribute("data-node") === id) target = n; });
      if (target) {
        reveal(target);
        if (window.requestAnimationFrame) requestAnimationFrame(function () { reveal(target); });
      }
    }

    nodes.forEach(function (n) {
      n.addEventListener("click", function () { pick(n.getAttribute("data-node"), null); });
    });
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        var sid = c.getAttribute("data-scene");
        var sc = data.scenes && data.scenes[sid];
        if (sc) pick(sc.target, sid);
      });
    });

    pick(data.default || (nodes[0] && nodes[0].getAttribute("data-node")), null);
  }

  function boot() {
    var roots = document.querySelectorAll(".explorer");
    for (var i = 0; i < roots.length; i++) init(roots[i]);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
