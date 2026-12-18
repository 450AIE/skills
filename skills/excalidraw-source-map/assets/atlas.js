/* atlas.js — 图集页交互：查看器（缩放 / 拖动 / 全屏 / 退出）
 * 用法：页面里写 <div class="viewer" data-zoom><div class="vp">…svg|img…</div></div>
 * 控件条、提示、退出按钮都由这里注入，页面里不要手写按钮。
 * 约束：只用标准 DOM API；滚轮在光标处缩放；全屏必须能退出（按钮 + Esc）。
 */
(function () {
  'use strict';

  var MIN_Z = 0.4;   // 相对「适应窗口」的最小缩放；不设上限，放大倍率不封顶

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

    // 画布的布局框必须固定成 viewBox 的原尺寸：之前 CSS 的 width/height:100%
    // 会覆盖 width 属性，让 SVG 先按容器缩放一次、transform 再缩一次，默认就小得读不清。
    // 这里改成固定像素宽高，缩放全部交给 transform，基准只有一个。
    var size = naturalSize(art);
    if (art.tagName.toLowerCase() === 'svg') {
      art.setAttribute('width', size.w);
      art.removeAttribute('height');
    }
    art.style.width = size.w + 'px';
    art.style.height = size.h + 'px';
    // 视口默认按图的宽高比撑开（宽度贴满卡片，整张图完整显示）；全屏时由 CSS 覆盖。
    vp.style.setProperty('--ar', size.w + ' / ' + size.h);
    var scale = 1, tx = 0, ty = 0, minS = 0.1;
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
      scale = f;
      center(scale);
      if (!keepUser) userZoomed = false;
      apply();
    }

    function zoomAt(next, cx, cy) {
      var b = box();
      if (cx === undefined) { cx = b.w / 2; cy = b.h / 2; }
      next = Math.max(next, minS);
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
      // 拖动不设边界，也不回弹；放大后想平移到哪里都可以
    }
    vp.addEventListener('pointerup', endDrag);
    vp.addEventListener('pointercancel', endDrag);

    vp.addEventListener('dblclick', function () {
      var f = fitScale();
      if (Math.abs(scale - f) < 0.02) {
        var target = Math.max(1, minS);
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
      // 没手动缩放过就适应新的全屏窗口；缩放过则保留当前倍率与位置，不强行弹回
      setTimeout(function () { if (!userZoomed) doFit(true); }, 30);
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
