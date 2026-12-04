/* The top bar on every page. It is the page's own menu: sticky, compact once past the first screen,
   out of the way while scrolling down, back as soon as you scroll up. On the home page it also marks
   the section you are in. Without this script the menu is simply sticky. */
(function () {
  var top = document.getElementById('top'); if (!top) return;
  var last = window.scrollY, ticking = false;
  var up = document.getElementById('totop');
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (up) up.addEventListener('click', function (e) {   /* go up without leaving #top in the address */
    e.preventDefault(); window.scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' });
  });
  var links = [].slice.call(top.querySelectorAll('.nav ul a'));
  var secs = links.map(function (a) { return document.getElementById((a.getAttribute('href').split('#')[1] || '')); });
  function update() {
    ticking = false;
    var y = window.scrollY;
    top.classList.toggle('stuck', y > Math.min(window.innerHeight * 0.6, 420));
    /* direction is measured from the last turning point, so a slow scroll still counts and a
       few pixels of jitter (images settling) do not */
    var d = y - last;
    if (y < 320) { top.classList.remove('away'); last = y; }
    else if (d > 12) { top.classList.add('away'); last = y; }            /* reading on: leave */
    else if (d < -12) { top.classList.remove('away'); last = y; }        /* looking for something: come back */
    if (up) up.classList.toggle('show', y > window.innerHeight * 1.2);
    var cur = -1, line = window.innerHeight * 0.35;
    secs.forEach(function (s, i) { if (s && s.getBoundingClientRect().top <= line) cur = i; });
    links.forEach(function (a, i) { a.classList.toggle('on', i === cur); });
  }
  window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  /* keyboard users tabbing into the menu always get it back */
  top.addEventListener('focusin', function () { top.classList.remove('away'); });
  update();
})();
