/*
site.js

Purpose
    Behavior of the Chladni Plate Animator display page (index.html). Each item
    of the index is an ordinary link whose target is the viewer, so the
    page works without this script. The script adds four conveniences:
    it marks the item on show; it names the item above the viewer; it
    keeps the address of the page in step, so that a link can point to
    one item (index.html#movie); and it moves the keyboard
    focus into the viewer, so that the keys of the item work at once.

Inputs
    The links of the element with id "index"; each has an id and an href.

Author: drafted by Claude for Duncan Carlsmith, 2026-11-24, for LectureWright; reused here 2026-12-17.
*/

(function () {
  'use strict';
  var viewer = document.getElementById('viewer');
  var title = document.getElementById('viewer-title');
  var own = document.getElementById('viewer-own');
  var links = Array.prototype.slice.call(document.querySelectorAll('#index a'));
  var chosen = false;   // true once the visitor has chosen an item of the index

  // Show one item: mark it in the index, name it above the viewer, and load it.
  function show(link, load) {
    links.forEach(function (other) { other.removeAttribute('aria-current'); });
    link.setAttribute('aria-current', 'page');
    title.textContent = link.textContent;
    own.href = link.getAttribute('href');
    if (load) { viewer.src = link.getAttribute('href'); }
    // Remember the item in the address without adding a step to the history.
    history.replaceState(null, '', '#' + link.id);
  }

  // A click loads the item through the link itself; the script only marks it.
  links.forEach(function (link) {
    link.addEventListener('click', function () { chosen = true; show(link, false); });
  });

  // When an item has loaded, give it the keyboard focus so that its keys work.
  // Before the visitor has chosen an item the focus is left alone, so that a keyboard user starts at the top of the page.
  viewer.addEventListener('load', function () {
    if (chosen) { viewer.focus(); }
  });

  // An address that names an item opens that item; otherwise the first item is marked.
  var named = document.getElementById(location.hash.slice(1));
  if (named && links.indexOf(named) >= 0) { show(named, true); } else { show(links[0], false); }
})();
