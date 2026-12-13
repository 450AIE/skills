/* atlas.js — 图集页交互：查看器（缩放 / 拖动 / 全屏 / 退出）
 * 用法：页面里写 <div class="viewer" data-zoom><div class="vp">…svg|img…</div></div>
 * 控件条、提示、退出按钮都由这里注入，页面里不要手写按钮。
 * 约束：只用标准 DOM API；滚轮在光标处缩放；全屏必须能退出（按钮 + Esc）。
 */
(function () {
  'use strict';

  var MIN_Z = 0.4;   // 相对「适应窗口」的最小缩放
  var MAX_Z = 3;     // 相对「适应窗口」的最大缩放

  function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }

  function naturalSize(el) {
    if (el.tagName.toLowerCase() === 'img') {
      return { w: el.naturalWidth || 1080, h: el.naturalHeight || 620 };
    }
    var vb = el.getAttribute('viewBox');
    if (vb) {
      var p = vb.trim().split(/[\s,]+/).map(Number);
      if (p.length === 4 && p[2] > 0 && p[3] > 0) return { w: p[2], h: p[3] };
    }
    return { w: el.clientWidth || 1080, h: el.clientHeight || 620 };
  }

  function make(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }

  function setup(root) {
    var vp = root.querySelector('.vp');
    if (!vp) return;
    var art = vp.querySelector('svg, img');
    if (!art) return;

    root.classList.add('is-viewer');
    if (!vp.querySelector('.tip')) {
      var tip = make('div', 'tip', '滚轮缩放 · 按住拖动 · 双击复位');
      vp.appendChild(tip);
    }

    var bar = make('div', 'vbar');
    var out = make('button', '', '−');
    var pct = make('span', 'lbl', '100%');
    var zin = make('button', '', '+');
    var fit = make('button', '', '适应');
    var one = make('button', '', '1:1');
    var fs = make('button', '', '全屏');
    bar.appendChild(out);
    bar.appendChild(pct);
    bar.appendChild(zin);
    bar.appendChild(make('span', 'sp'));
    bar.appendChild(fit);
    bar.appendChild(one);
    bar.appendChild(fs);
    root.appendChild(bar);

    var exit = make('button', 'vfs-exit', '退出全屏 ✕');
    exit.setAttribute('type', 'button');
    root.appendChild(exit);

    // width="100%" 的 SVG 布局宽是容器宽，而 viewBox 宽是画布宽。两套基准混用，
    // transform: scale 上界就没法算：放大到刚好贴边时，右侧会被 .vp 裁掉。
    // 这里把布局宽固定成画布宽，缩放全部交给 transform，基准只有一个。
    var size = naturalSize(art);
    if (art.tagName.toLowerCase() === 'svg') {
      art.setAttribute('width', size.w);
      art.removeAttribute('height');
    }
    var scale = 1, tx = 0, ty = 0, minS = 0.1, maxS = 3;
    var userZoomed = false;

    function box() {
      return { w: vp.clientWidth, h: vp.clientHeight };
    }

    function fitScale() {
      var b = box();
      if (!b.w || !b.h) return 1;
      return Math.min(b.w / size.w, b.h / size.h);
    }

    function apply() {
      art.style.transform = 'translate(' + tx + 'px,' + ty + 'px) scale(' + scale + ')';
      pct.textContent = Math.round(scale * 100) + '%';
    }

    function center(s) {
      var b = box();
      tx = (b.w - size.w * s) / 2;
      ty = (b.h - size.h * s) / 2;
    }

    function doFit(keepUser) {
      var f = fitScale();
      minS = f * MIN_Z;
      maxS = Math.max(f * MAX_Z, 1);
      // f 是「刚好装下」的比例。放大一旦超过 f，必然有一侧被裁：
      // 宽度按 f 贴边时再乘 1.1，右侧就直接被 .vp 切掉。
      // 所以这里不设「至少 0.8」的下限，图小就让它小，读不清由用户自己放大或全屏。
      scale = Math.min(maxS, f);
      center(scale);
      if (!keepUser) userZoomed = false;
      apply();
    }

    function zoomAt(next, cx, cy) {
      var b = box();
      if (cx === undefined) { cx = b.w / 2; cy = b.h / 2; }
      next = clamp(next, minS, maxS);
      if (next === scale) return;
      var k = next / scale;
      tx = cx - (cx - tx) * k;
      ty = cy - (cy - ty) * k;
      scale = next;
      userZoomed = true;
      apply();
    }

    out.addEventListener('click', function () { zoomAt(scale / 1.25); });
    zin.addEventListener('click', function () { zoomAt(scale * 1.25); });
    fit.addEventListener('click', function () { doFit(); });
    one.addEventListener('click', function () {
      zoomAt(1, box().w / 2, box().h / 2);
      userZoomed = false;
    });

    vp.addEventListener('wheel', function (e) {
      if (e.ctrlKey === false && Math.abs(e.deltaY) < 1) return;
      e.preventDefault();
      var r = vp.getBoundingClientRect();
      var cx = e.clientX - r.left, cy = e.clientY - r.top;
      zoomAt(scale * Math.exp(-e.deltaY * 0.0015), cx, cy);
    }, { passive: false });

    var dragging = false, sx = 0, sy = 0, ox = 0, oy = 0;
    vp.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      dragging = true; sx = e.clientX; sy = e.clientY; ox = tx; oy = ty;
      vp.classList.add('grabbing');
      if (vp.setPointerCapture) vp.setPointerCapture(e.pointerId);
    });
    vp.addEventListener('pointermove', function (e) {
      if (!dragging) return;
      tx = ox + (e.clientX - sx);
      ty = oy + (e.clientY - sy);
      apply();
    });
    function endDrag() {
      if (!dragging) return;
      dragging = false;
      vp.classList.remove('grabbing');
      // 出界回弹：至少留 80px 可见
      var b = box(), w = size.w * scale, h = size.h * scale;
      if (w <= b.w) tx = (b.w - w) / 2; else tx = clamp(tx, b.w - w - 80, 80);
      if (h <= b.h) ty = (b.h - h) / 2; else ty = clamp(ty, b.h - h - 80, 80);
      apply();
    }
    vp.addEventListener('pointerup', endDrag);
    vp.addEventListener('pointercancel', endDrag);

    vp.addEventListener('dblclick', function () {
      var f = fitScale();
      if (Math.abs(scale - f) < 0.02) {
        var target = clamp(1, minS, maxS);
        zoomAt(target, box().w / 2, box().h / 2);
        userZoomed = false;
      } else {
        doFit();
      }
    });

    fs.addEventListener('click', function () {
      if (root.requestFullscreen) root.requestFullscreen();
      else if (root.webkitRequestFullscreen) root.webkitRequestFullscreen();
    });
    exit.addEventListener('click', function () {
      if (document.exitFullscreen) document.exitFullscreen();
      else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
    });
    document.addEventListener('fullscreenchange', function () {
      var on = document.fullscreenElement === root;
      fs.textContent = on ? '退出全屏' : '全屏';
      if (on) setTimeout(function () { doFit(true); }, 30);
      else setTimeout(function () { doFit(true); }, 30);
    });

    // 折叠块展开后高度从 0 变正常：没手动缩放过就重新适应
    if (window.ResizeObserver) {
      var ro = new ResizeObserver(function () {
        if (!userZoomed) doFit(true);
      });
      ro.observe(vp);
    }

    doFit();
  }

  function boot() {
    var list = document.querySelectorAll('.viewer[data-zoom]');
    for (var i = 0; i < list.length; i++) setup(list[i]);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
