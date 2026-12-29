/* The hero sentence: two pickers, a line of copy that follows them, and a ten-second rotation
   that cross-fades between pairings until a visitor touches either picker. A thin line under the
   two words counts the ten seconds down and goes away when the rotation stops. */
(function () {
  var data = JSON.parse(document.getElementById('picker-data').textContent);
  var A = data.who, B = data.what, TOUR = data.tour;
  var who = document.getElementById('who'), what = document.getElementById('what');
  var whoTxt = document.getElementById('whoTxt'), whatTxt = document.getElementById('whatTxt');
  var answer = document.getElementById('answer');
  if (!who || !what) return;

  function paint() {
    whoTxt.textContent = who.value; whatTxt.textContent = what.value;
    answer.innerHTML = '<b>' + A[who.value] + '</b> On ' + B[what.value] + '.';
  }
  function measure(el, txt) {
    var m = el.parentNode.querySelector('.measure');
    if (!m) { m = document.createElement('span'); m.className = 'measure'; el.parentNode.appendChild(m); }
    m.textContent = txt; return m.getBoundingClientRect().width;
  }
  /* old word ghosts out while the new one comes in; the box eases between the two measured widths */
  function swap(el, txt) {
    var oldTxt = el.textContent; if (oldTxt === txt) return;
    var w0 = measure(el, oldTxt), w1 = measure(el, txt);
    var ghost = document.createElement('span'); ghost.className = 'ghost'; ghost.textContent = oldTxt;
    el.parentNode.insertBefore(ghost, el);
    el.style.transition = 'none'; el.style.width = w0 + 'px'; el.style.opacity = 0; el.textContent = txt;
    void el.offsetWidth; el.style.transition = '';
    requestAnimationFrame(function () { el.style.width = w1 + 'px'; el.style.opacity = 1; ghost.style.opacity = 0; });
    setTimeout(function () { ghost.remove(); el.style.width = ''; }, 650);
  }
  var busy = false;
  function fadeTo(fn) {
    if (busy) return; busy = true; setTimeout(function () { busy = false; }, 720);
    fn();
    swap(whoTxt, who.value); swap(whatTxt, what.value);
    answer.classList.add('fade');
    setTimeout(function () { answer.innerHTML = '<b>' + A[who.value] + '</b> On ' + B[what.value] + '.'; answer.classList.remove('fade'); }, 300);
  }
  var step = 0, timer = null;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var sentence = document.querySelector('.sentence');
  function thread() { sentence.classList.remove('run'); void sentence.offsetWidth; sentence.classList.add('run'); }   /* the ten-second line under the words starts again */
  function tick() { step = (step + 1) % TOUR.length; fadeTo(function () { who.value = TOUR[step][0]; what.value = TOUR[step][1]; }); thread(); }
  function start() { if (reduce || timer) return; timer = setInterval(tick, 10000); thread(); }
  function stop() { clearInterval(timer); timer = null; sentence.classList.remove('run'); }
  who.onchange = what.onchange = function () { stop(); paint(); };
  ['pointerdown', 'focusin', 'touchstart'].forEach(function (ev) {
    sentence.addEventListener(ev, stop, { passive: true });
  });
  document.addEventListener('visibilitychange', function () { document.hidden ? stop() : start(); });
  paint();

  /* the sentence and its line of copy keep the height of the tallest pairing in the rotation, so the
     sentence above and the byline and buttons below stay where they are while the words change */
  var say = document.querySelector('.say'), probe = null, rt = null;
  function reserve() {
    if (!probe) {
      var box = document.createElement('div'); box.setAttribute('aria-hidden', 'true');
      box.style.cssText = 'height:0;overflow:hidden;visibility:hidden';
      probe = say.cloneNode(true);
      probe.querySelectorAll('[id]').forEach(function (n) { n.removeAttribute('id'); });
      box.appendChild(probe); say.parentNode.appendChild(box);
    }
    var t = probe.querySelectorAll('.pick > span:first-child'), ans = probe.querySelector('.answer .bar'), max = 0;
    TOUR.forEach(function (p) {
      t[0].textContent = p[0]; t[1].textContent = p[1]; ans.innerHTML = '<b>' + A[p[0]] + '</b> On ' + B[p[1]] + '.';
      max = Math.max(max, probe.offsetHeight);
    });
    say.style.minHeight = max + 'px';
  }
  if (say) { reserve(); window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(reserve, 150); }); }
  start();
})();

/* a link to something inside a closed fold opens the fold first */
document.addEventListener('click', function (e) {
  var a = e.target.closest('a[href^="#"]'); if (!a) return;
  var el = document.getElementById(a.getAttribute('href').slice(1)); if (!el) return;
  var d = el.closest('details'); if (d && !d.open) d.open = true;
});

/* the note band: rotate through the day's notes, pause while hovered or focused */
(function () {
  var band = document.querySelector('.noteband'); if (!band) return;
  var items = band.querySelectorAll('.nb-item'); if (items.length < 2) return;
  var idx = band.querySelector('#nbIdx'), i = 0, timer = null;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function show(n) {
    items[i].classList.remove('on'); i = (n + items.length) % items.length; items[i].classList.add('on');
    if (idx) idx.textContent = i + 1;
  }
  function start() { if (reduce || timer) return; timer = setInterval(function () { show(i + 1); }, 8000); }
  function stop() { clearInterval(timer); timer = null; }
  band.addEventListener('mouseenter', stop); band.addEventListener('mouseleave', start);
  band.addEventListener('focusin', stop); band.addEventListener('focusout', start);
  band.addEventListener('touchstart', stop, { passive: true });
  document.addEventListener('visibilitychange', function () { document.hidden ? stop() : start(); });
  start();
})();

/* the experiences strip: all ten drift slowly to the left and loop. Hover or keyboard focus holds
   it; a drag, a sideways swipe or a sideways scroll moves it by hand. Without this script, or for
   people who asked for less motion, it stays a plain row that scrolls sideways. */
(function () {
  var box = document.querySelector('.work4'), track = box && box.querySelector('.track'); if (!track) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var n = track.children.length, i, c;
  for (i = 0; i < n; i++) {                       /* a second set, so the loop has no seam */
    c = track.children[i].cloneNode(true);
    c.setAttribute('aria-hidden', 'true'); c.tabIndex = -1; track.appendChild(c);
  }
  box.classList.add('drift');
  var SPEED = 28;                                 /* px a second */
  var pos = 0, last = 0, raf = 0, seen = !('IntersectionObserver' in window), hover = false, focus = false, drag = null, moved = false;
  function put() {
    var p = track.children[n].offsetLeft - track.children[0].offsetLeft;   /* one full set */
    pos = ((pos % p) + p) % p;
    track.style.transform = 'translate3d(' + -pos + 'px,0,0)';
  }
  function tick(t) {
    raf = requestAnimationFrame(tick);
    if (last) pos += SPEED * Math.min(t - last, 100) / 1000;
    last = t; put();
  }
  function sync() {
    var on = seen && !hover && !focus && !drag && !document.hidden;
    if (on && !raf) { last = 0; raf = requestAnimationFrame(tick); }
    if (!on && raf) { cancelAnimationFrame(raf); raf = 0; }
  }
  if (!seen) new IntersectionObserver(function (es) { seen = es[es.length - 1].isIntersecting; sync(); }).observe(box);
  document.addEventListener('visibilitychange', sync);
  box.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { hover = true; sync(); } });
  box.addEventListener('pointerleave', function () { hover = false; sync(); });
  box.addEventListener('focusin', function (e) {          /* tabbing in: stop and bring that tile to the left edge */
    var tile = e.target.closest('.tile'); if (!tile || !tile.matches(':focus-visible')) return;
    focus = true; sync(); box.scrollLeft = 0; pos = tile.offsetLeft; put();
  });
  box.addEventListener('focusout', function () { focus = false; sync(); });
  box.addEventListener('pointerdown', function (e) { if (e.button) return; drag = { x: e.clientX, pos: pos, id: e.pointerId }; moved = false; sync(); });
  box.addEventListener('pointermove', function (e) {
    if (!drag) return;
    var dx = e.clientX - drag.x;
    if (!moved && Math.abs(dx) < 6) return;
    if (!moved) { moved = true; box.setPointerCapture(drag.id); }
    pos = drag.pos - dx; put();
  });
  function drop() { drag = null; sync(); }
  box.addEventListener('pointerup', drop); box.addEventListener('pointercancel', drop);
  box.addEventListener('click', function (e) { if (moved) { e.preventDefault(); moved = false; } }, true);   /* a drag is not a click */
  box.addEventListener('dragstart', function (e) { e.preventDefault(); });
  box.addEventListener('wheel', function (e) {
    if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
    e.preventDefault(); pos += e.deltaX; put();
  }, { passive: false });
  put(); sync();
})();

/* arrows get a span so they can nudge on hover; blocks below the first screen rise in once.
   Nothing is hidden unless this runs, and nothing moves for people who asked for less motion. */
(function () {
  document.querySelectorAll('a').forEach(function (a) {
    var n = a.lastChild;
    if (!n || n.nodeType !== 3) return;
    var m = n.nodeValue.match(/^([\s\S]*?)(\S*)[\s\u00a0]*([\u2197\u2192])\s*$/); if (!m) return;
    n.nodeValue = m[1];
    var w = document.createElement('span'); w.className = 'nw'; w.textContent = m[2] ? m[2] + '\u00a0' : '';   /* the arrow stays with its word */
    var s = document.createElement('span'); s.className = 'arr ' + (m[3] === '\u2197' ? 'ne' : 'e'); s.textContent = m[3];
    w.appendChild(s); a.appendChild(w);
  });
  if (!('IntersectionObserver' in window)) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
  }, { rootMargin: '100000px 0px -8% 0px' });   /* anything already above the screen counts as seen */
  var groups = ['.shead', '.strip a', '.services li', '.cta', '.sub > .subhead', '.stagerow', '.stagelead', '.upnext', '.fold', '.latest', '.ch', 'footer'];
  groups.forEach(function (sel) {
    var k = 0, lastTop = null;
    document.querySelectorAll(sel).forEach(function (el) {
      var top = el.getBoundingClientRect().top;
      if (top < window.innerHeight) return;            /* already on screen at load: leave it alone */
      k = (lastTop !== null && Math.abs(top - lastTop) < 4) ? k + 1 : 0; lastTop = top;   /* stagger a row */
      el.style.setProperty('--d', Math.min(k, 5) * 0.07 + 's');
      el.classList.add('rv'); io.observe(el);
    });
  });
})();
