// Copy exactly the visible source plus any explicitly linked prefix (Mermaid theme),
// inject an accessible skip link, and wire optional homepage scenario filtering.
const isEn = document.documentElement.lang.toLowerCase().startsWith('en');

// 1. Accessible skip-to-content link
const mainEl = document.querySelector('main');
if (mainEl && !document.querySelector('.skip-link')) {
  if (!mainEl.id) mainEl.id = 'content';
  const skip = document.createElement('a');
  skip.className = 'skip-link';
  skip.href = '#' + mainEl.id;
  skip.textContent = isEn ? 'Skip to content' : '跳至正文';
  document.body.prepend(skip);
}

// 2. Mark CLI command rows so CSS renders a non-selectable "$ " prompt
for (const row of document.querySelectorAll('.copy-row')) {
  const code = row.querySelector('pre code')?.textContent.trim() || '';
  if (/^(npx |python3? |\/plugin )/.test(code)) {
    row.classList.add('is-cmd');
  }
}

// 3. Copy controls
const ICONS = {
  copy: '<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path d="M10.5 3.5v-.5A1 1 0 0 0 9.5 2H3a1 1 0 0 0-1 1v6.5a1 1 0 0 0 1 1h.5"/></svg>',
  done: '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3 8.5 3.2 3.2L13 4.8"/></svg>',
};
const copyText = isEn
  ? { copy: 'Copy', code: 'Copy code', done: 'Copied', separator: ': ', manual: 'Copy the full text manually', selected: 'Selected; copy manually', failed: 'Could not copy automatically. The full text is selected; use the Copy menu, ⌘C, or Ctrl+C.' }
  : { copy: '复制', code: '复制代码', done: '已复制', separator: '：', manual: '手动复制完整内容', selected: '已选中，请手动复制', failed: '未能自动复制。完整内容已选中，可用复制菜单或 ⌘C / Ctrl+C 复制。' };
const show = (button, name, title) => {
  button.innerHTML = ICONS[name];
  button.title = title;
  button.classList.toggle('done', name === 'done');
};
const status = document.createElement('p');
status.className = 'sr-only';
status.setAttribute('role', 'status');
document.body.append(status);
for (const button of document.querySelectorAll('[data-copy]')) {
  const source = document.getElementById('code-' + button.dataset.copy);
  const prefix = button.dataset.copyPrefix
    ? document.getElementById('code-' + button.dataset.copyPrefix) : null;
  if (!source || (button.dataset.copyPrefix && !prefix)) continue;
  show(button, 'copy', copyText.copy);
  button.hidden = false;
  const label = button.getAttribute('aria-label') || copyText.code;
  let timer;
  button.addEventListener('click', async () => {
    const text = (prefix ? prefix.textContent.trim() + '\n' : '') + source.textContent;
    const container = button.closest('.copy-row, .codebox, .block');
    clearTimeout(timer);
    status.textContent = '';
    try {
      await navigator.clipboard.writeText(text);
      container.querySelector('.copy-fallback')?.remove();
      show(button, 'done', copyText.done);
      status.textContent = label + copyText.separator + copyText.done;
    } catch {
      // Keep the theme in the manual fallback too; never select only the example body.
      let field = container.querySelector('.copy-fallback');
      if (!field) {
        field = document.createElement('textarea');
        field.className = 'copy-fallback';
        field.readOnly = true;
        field.setAttribute('aria-label', label + copyText.separator + copyText.manual);
        container.append(field);
      }
      field.value = text;
      field.focus();
      field.select();
      button.title = copyText.selected;
      status.textContent = copyText.failed;
    }
    timer = setTimeout(() => show(button, 'copy', copyText.copy), 1800);
  });
}

// 4. Optional homepage scenario quick-filter
const filterBar = document.querySelector('[data-workflow-filter]');
if (filterBar) {
  const buttons = [...filterBar.querySelectorAll('[data-scenario]')];
  const items = [...document.querySelectorAll('.skill-list .skill')];
  const countEl = document.querySelector('.skill-count');
  const defaultCount = countEl ? countEl.textContent : '';
  const applyScenario = (scenario) => {
    let matched = 0;
    buttons.forEach((btn) => {
      btn.setAttribute('aria-pressed', String(btn.dataset.scenario === scenario));
    });
    items.forEach((item) => {
      const tags = (item.dataset.scenarios || '').split(/\s+/).filter(Boolean);
      const isAll = scenario === 'all';
      const hit = isAll || tags.includes(scenario);
      if (hit) matched += 1;
      item.classList.toggle('is-match', !isAll && hit);
      item.classList.toggle('is-dimmed', !isAll && !hit);
    });
    if (countEl) {
      if (scenario === 'all') {
        countEl.textContent = defaultCount;
      } else {
        countEl.textContent = isEn
          ? `${matched} of ${items.length} skills match this step`
          : `匹配 ${matched} / ${items.length} 个技能`;
      }
    }
  };
  buttons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = btn.getAttribute('aria-pressed') === 'true' && btn.dataset.scenario !== 'all'
        ? 'all'
        : btn.dataset.scenario;
      applyScenario(next);
    });
  });
  filterBar.hidden = false;
}
