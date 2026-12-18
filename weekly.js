'use strict';
(() => {
  document.documentElement.classList.add('js');
  const $ = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const key = 'hci-weekly.saved.v1';
  const canonical = $('link[rel="canonical"]').href;
  const saveButtons = all('[data-save]');
  const clean = doi => doi.trim().toLowerCase().replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '');
  let timer, saved = new Set(), memoryOnly = false;
  let applyFilters = () => {};

  function notify(text) {
    const toast = $('#toast');
    toast.textContent = text;
    toast.classList.add('visible');
    clearTimeout(timer);
    timer = setTimeout(() => toast.classList.remove('visible'), 2300);
  }

  async function copy(text, message) {
    try {
      await navigator.clipboard.writeText(text);
      notify(message);
    } catch {
      window.prompt('请复制以下内容', text);
    }
  }

  function sync() {
    const n = saved.size;
    $('#count').textContent = n;
    $('#count').hidden = !n;
    $('.saved').setAttribute('aria-label', '我的收藏，' + n + ' 篇');
    for (const button of saveButtons) {
      const present = saved.has(clean(button.dataset.save));
      button.setAttribute('aria-pressed', present);
      button.title = present ? '取消收藏' : '收藏';
    }
    applyFilters();
  }

  function restore() {
    if (!memoryOnly) {
      try {
        const items = JSON.parse(localStorage.getItem(key) || '[]');
        if (!Array.isArray(items)) throw new TypeError('Invalid bookmarks');
        saved = new Set(items.map(clean));
      } catch { memoryOnly = true; }
    }
    sync();
  }
  window.addEventListener('storage', event => {
    if (event.key === key || event.key === null) restore();
  });
  window.addEventListener('pageshow', e => { if (e.persisted) restore(); });

  for (const button of saveButtons) {
    button.addEventListener('click', () => {
      const code = clean(button.dataset.save);
      const had = saved.delete(code);
      if (!had) saved.add(code);
      try {
        if (!memoryOnly) localStorage.setItem(key, JSON.stringify([...saved]));
      } catch { memoryOnly = true; }
      sync();
      if (button.closest('[hidden]')) {
        ($('#results article:not([hidden]) [data-save]') || $('#blank button')).focus();
      }
      notify((had ? '已取消收藏' : '已加入收藏') + (memoryOnly ? '（仅在本页有效）' : ''));
    });
  }

  for (const btn of all('[data-share]')) {
    btn.addEventListener('click', () => {
      const fragment = btn.dataset.share;
      copy(canonical + (fragment ? '#' + fragment : ''), fragment ? '已复制单篇链接' : '已复制本期链接');
    });
  }

  for (const btn of all('[data-copy]')) {
    btn.addEventListener('click', () => {
      const paper = btn.closest('article');
      const lines = [...paper.querySelectorAll('h3,.rq,.proposal dd')].map(el => el.textContent);
      lines.unshift('HCI Weekly · 实验构想（待验证）');
      lines.push(paper.querySelector('a[href^="https://doi.org/"]').href, canonical + '#' + paper.id);
      copy(lines.join('\n\n'), '已复制研究问题、草图、设备和来源');
    });
  }

  const protocol = $('[data-protocol]');
  if (protocol) protocol.addEventListener('click', () => {
    const lines = all('.protocol li').map((el, i) => (i + 1) + '. ' + el.textContent);
    const followup = $('.protocol ol + p').textContent;
    copy(['HCI Weekly · 思维探针草案（待验证）', ...lines, followup, canonical+'#dives'].join('\n'), '已复制提问和来源');
  });

  function catalog() {
    const form = $('#filters'), list = $('#results');
    const { q, journal, issue, sort } = form.elements;
    const toggle = $('#saved-only'), chips = all('[data-q]');
    const entries = all('#results article').map(node => ({
      node, code: clean(node.querySelector('[data-save]').dataset.save),
      words: (node.textContent + ' ' + node.dataset.keywords).normalize('NFKC').toLowerCase()
    }));
    let mine = false, byDate = false;
    function readURL() {
      const params = new URLSearchParams(location.search);
      for (const el of [q, journal, issue, sort]) {
        el.value = params.get(el.name) || '';
        if (el.selectedIndex === -1) el.selectedIndex = 0;
      }
      mine = params.get('saved') === '1';
    }

    applyFilters = function() {
      const query = q.value.trim().normalize('NFKC').toLowerCase().replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '');
      const terms = query.split(/\s+/);
      if (byDate !== (sort.value === 'date')) {
        byDate = !byDate;
        const order = byDate ? [...entries].sort((a,b) => b.node.dataset.date.localeCompare(a.node.dataset.date)) : entries;
        list.replaceChildren(...order.map(entry => entry.node));
      }
      let count = 0;
      for (const {node, words, code} of entries) {
        node.hidden = (mine && !saved.has(code)) ||
          (!!journal.value && node.dataset.journal !== journal.value) ||
          (!!issue.value && node.dataset.issue !== issue.value) ||
          !terms.every(term => words.includes(term));
        if (!node.hidden) count++;
      }
      toggle.setAttribute('aria-pressed', mine);
      for (const btn of chips) btn.setAttribute('aria-pressed', query === btn.dataset.q.toLowerCase());
      $('#hits').textContent = (mine ? '我的收藏' : count === entries.length ? '全部' : '找到') + ' ' + count + ' 篇';
      $('#blank').hidden = count > 0;
      $('#blank p').textContent = mine && !saved.size ? '还没有收藏。点击论文旁的书签，即可存到这里。' : '没有匹配的论文，试试减少关键词或筛选条件。';
    };

    function update() {
      const url = new URL(location.href);
      url.search = url.hash = '';
      for (const el of [q,journal,issue,sort]) if (el.value) url.searchParams.set(el.name, el.value);
      if (mine) url.searchParams.set('saved','1');
      history.replaceState(null,'',url);
      applyFilters();
    }
    function reset(e) {
      e.preventDefault();
      for (const el of [q,journal,issue,sort]) el.value = '';
      mine = false;
      update();
      q.focus();
    }
    form.addEventListener('submit', e => {e.preventDefault(); update();});
    form.addEventListener('input', update);
    form.addEventListener('reset', reset);
    $('#blank button').addEventListener('click', reset);
    for (const btn of chips) btn.addEventListener('click', e => {
      e.preventDefault();
      q.value = btn.getAttribute('aria-pressed') === 'true' ? '' : btn.dataset.q;
      update();
    });
    toggle.addEventListener('click', () => {mine = !mine; update();});
    window.addEventListener('popstate', () => {readURL(); applyFilters();});
    readURL();
  }

  function issueReader() {
    const links = all('.mast nav a');
    const blocks = links.map(a => $(a.hash));
    const aliases = {selection:'dives', extra:'surprises', question:'overview'};
    const mast = $('.mast');
    let frame;
    function active() {
      frame = 0;
      const edge = mast.offsetHeight + 72;
      let current = -1;
      blocks.forEach((block, i) => {if (block.getBoundingClientRect().top < edge) current = i;});
      if ($('#method').getBoundingClientRect().top < edge) current = -1;
      links.forEach((a,i) => i === current ? a.setAttribute('aria-current','location') : a.removeAttribute('aria-current'));
    }
    function visit() {
      const target = location.hash.slice(1);
      if (!target) return;
      const el = document.getElementById(aliases[target] || target);
      if (!el) return;
      const detail = el.matches('article, #method') && el.querySelector('details');
      if (detail) detail.open = true;
      if (detail || aliases[target]) {
        el.scrollIntoView({block:'start'});
        if (detail) detail.querySelector('summary').focus({preventScroll:true});
      }
    }
    for (const btn of all('[data-expand]')) {
      const items = [...btn.closest('.block').querySelectorAll('details')];
      function update() {
        const open = items.every(item => item.open);
        btn.setAttribute('aria-pressed', open);
        btn.firstChild.nodeValue = open ? '收起全部 ' : '展开全部 ';
      }
      for (const item of items) item.addEventListener('toggle',update);
      btn.addEventListener('click', () => {
        const open = !items.every(item => item.open);
        for (const item of items) item.open = open;
        update();
      });
    }
    function scroll() { if (!frame) frame = requestAnimationFrame(active); }
    window.addEventListener('scroll',scroll,{passive:true});
    window.addEventListener('resize',scroll);
    window.addEventListener('hashchange',visit);
    document.addEventListener('click', e => {
      const a = e.target.closest('a[href^="#"]');
      if (a && a.hash === location.hash) visit();
    });
    document.addEventListener('keydown', e => {
      if (e.key !== 'Escape') return;
      const item = e.target.closest('details[open]');
      if (!item) return;
      item.open = false;
      item.querySelector('summary').focus();
    });
    visit();
    active();
  }
  if ($('#filters')) catalog();
  else issueReader();
  restore();
})();
