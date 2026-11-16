/* SERUMAYGED AI static operations portal. No network calls, no live telemetry. */
(() => {
  'use strict';
  document.documentElement.classList.add('js');
  const sidebar = document.querySelector('#nav-links');
  const toggle = document.querySelector('.menu-toggle');
  const backdrop = document.querySelector('.nav-backdrop');
  const crumb = document.querySelector('#crumb');
  const links = [...document.querySelectorAll('.side-nav a, .side-footer a')];
  const search = document.querySelector('#portal-search');
  const status = document.querySelector('#search-status');
  const cards = [...document.querySelectorAll('[data-portal-card]')];
  const groups = [...document.querySelectorAll('[data-filter-group]')];
  const activeFilter = {};
  const mobile = window.matchMedia('(max-width: 900px)');
  let statusTimer = 0;

  /* Mobile menu: focus moves into the drawer, Tab stays inside it, Escape returns focus */
  const isOpen = () => Boolean(sidebar && sidebar.classList.contains('open'));
  const focusDrawer = () => {
    if (isOpen() && links[0] && !sidebar.contains(document.activeElement)) links[0].focus();
  };
  const setMenu = (open, restoreFocus = false) => {
    if (!sidebar || !toggle) return;
    sidebar.classList.toggle('open', open);
    toggle.setAttribute('aria-expanded', String(open));
    if (backdrop) backdrop.hidden = !open;
    // Try now and again shortly: the drawer is visibility:hidden until the open class has been rendered.
    if (open) { focusDrawer(); window.setTimeout(focusDrawer, 60); }
    if (!open && restoreFocus) toggle.focus();
  };
  if (toggle) toggle.addEventListener('click', () => setMenu(!isOpen(), true));
  if (backdrop) backdrop.addEventListener('click', () => setMenu(false, true));
  if (mobile.addEventListener) mobile.addEventListener('change', () => { if (!mobile.matches && isOpen()) setMenu(false); });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && isOpen()) {
      setMenu(false, true);
      return;
    }
    if (event.key === 'Tab' && isOpen() && mobile.matches) {
      const first = links[0];
      const last = links[links.length - 1];
      const inside = sidebar.contains(document.activeElement);
      if (!inside || (event.shiftKey && document.activeElement === first)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
    if (event.key === '/' && !typing && search && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      search.focus();
    }
  });

  /* Active navigation state */
  const setActive = (hash) => {
    let match = null;
    links.forEach((link) => {
      const on = link.getAttribute('href') === hash;
      link.classList.toggle('active', on);
      if (on) { link.setAttribute('aria-current', 'location'); match = link; } else { link.removeAttribute('aria-current'); }
    });
    if (match && crumb) crumb.textContent = match.lastChild.textContent.trim();
  };
  links.forEach((link) => link.addEventListener('click', () => { setActive(link.getAttribute('href')); setMenu(false); }));
  const observed = links.map((link) => document.querySelector(link.getAttribute('href'))).filter(Boolean);
  if ('IntersectionObserver' in window && observed.length) {
    const observer = new IntersectionObserver((entries) => {
      entries.filter((entry) => entry.isIntersecting).forEach((entry) => setActive('#' + entry.target.id));
    }, { rootMargin: '-30% 0px -60% 0px' });
    observed.forEach((section) => observer.observe(section));
  }

  /* Search + status filters */
  const announce = (message) => {
    if (!status) return;
    window.clearTimeout(statusTimer);
    // Debounced so a screen reader announces the final count, not every keystroke.
    statusTimer = window.setTimeout(() => { status.textContent = message; }, message ? 300 : 0);
  };
  const apply = () => {
    const query = search ? search.value.trim().toLowerCase() : '';
    const terms = query.split(/\s+/).filter(Boolean);
    let visible = 0;
    cards.forEach((card) => {
      const grid = card.parentElement;
      const filter = activeFilter[grid.id] || 'all';
      const text = (card.dataset.search + ' ' + card.textContent).toLowerCase();
      const show = terms.every((term) => text.includes(term)) && (filter === 'all' || card.dataset.status === filter);
      card.hidden = !show;
      if (show) visible += 1;
    });
    document.querySelectorAll('.empty-state').forEach((empty) => {
      empty.hidden = Boolean(empty.parentElement.querySelector('[data-portal-card]:not([hidden])'));
    });
    const filtering = query || Object.values(activeFilter).some((value) => value !== 'all');
    announce(filtering ? `${visible} of ${cards.length} catalogue cards shown${query ? ` for “${query}”` : ''}.` : '');
  };
  groups.forEach((group) => {
    const target = group.dataset.filterGroup;
    activeFilter[target] = 'all';
    group.addEventListener('click', (event) => {
      const chip = event.target.closest('[data-filter]');
      if (!chip) return;
      activeFilter[target] = chip.dataset.filter;
      group.querySelectorAll('[data-filter]').forEach((item) => {
        const on = item === chip;
        item.classList.toggle('active', on);
        item.setAttribute('aria-pressed', String(on));
      });
      apply();
    });
  });
  if (search) {
    search.addEventListener('input', apply);
    search.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && search.value) {
        search.value = '';
        apply();
      } else if (event.key === 'Enter') {
        const first = cards.find((card) => !card.hidden);
        if (first) first.scrollIntoView({ block: 'center' });
      }
    });
  }
})();
