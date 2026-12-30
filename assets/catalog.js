(() => {
  const $ = selector => document.querySelector(selector);
  const en = document.documentElement.lang === 'en';
  const t = (ru, english) => en ? english : ru;
  const locale = t('ru-RU', 'en-US');
  const fmt = new Intl.NumberFormat(locale, {maximumFractionDigits: 2});
  const money = n => fmt.format(n) + ' ₽';
  const gb = t('ГБ', 'GB');
  const daily = t('в сутки', 'per day');
  const unlimited = t('Безлимит', 'Unlimited');
  const days = n => n + t(' дн.', ' d');
  const clean = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
    .replace(/[-‐‑–—’']/g, ' ').replace(/\s+/g, ' ').trim();
  const element = (tag, text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  const body = $('#tariffs tbody');
  const search = $('#query');
  const sort = $('#sort');
  const duration = $('#duration');
  const modal = $('#plans');
  const size = $('#size');
  const zone = $('#zone');
  const planSort = $('#plan-sort');
  const checked = $('#checked');
  const backup = new URL('prices.json.gz', document.currentScript.src);
  const feed = 'https://esimtotrip.com/feeds/esim-prices.json';
  const rows = Array.from(body.rows, (tr, rank) => ({
    tr, rank, ...tr.dataset, label: tr.querySelector('th a span:nth-child(2)').textContent,
    aliases: tr.dataset.search.split(' | ').map(clean),
    button: tr.querySelector('button')
  }));
  const byName = new Map(rows.map(row => [row.name, row]));
  const byCode = new Map(rows.filter(row => row.code).map(row => [row.code, row]));
  let scope = '', limit = 15, selected, activeData;

  function filter(reset = true) {
    if (reset) limit = 15;
    const q = clean(search.value);
    const code = byCode.get(q.toUpperCase());
    const exact = q && q.length <= 3 && rows.some(row => row.aliases.includes(q));
    const visible = rows.filter(row => {
      const match = code ? row === code : exact ? row.aliases.includes(q) :
        !q || row.aliases.some(alias => alias.includes(q));
      return match && (!scope || row.scope === scope) && (!row.plans || row.plans.length);
    });
    const order = sort.value;
    function price(row) {
      const cell = row.tr.cells[order === '5' ? 4 : Number(order) + 1];
      return Number(cell.dataset.price) || Infinity;
    }
    const collator = new Intl.Collator(locale, {numeric: true});
    if (order !== 'featured') visible.sort((a, b) => {
      const delta = order === 'abc' ? 0 : price(a) - price(b);
      return delta || collator.compare(a.label, b.label);
    });
    const shown = visible.slice(0, limit);
    for (const {tr} of rows) tr.hidden = true;
    for (const {tr} of shown) {
      tr.hidden = false;
      body.append(tr);
    }
    $('#results').textContent = t('Направления', 'Destinations') + ' · ' + shown.length + ' / ' + visible.length;
    $('#show-all').hidden = visible.length <= limit + 15;
    $('#more').hidden = visible.length <= limit;
    $('#more span').textContent = Math.min(15, Math.max(0, visible.length - limit));
    $('.empty').hidden = !!visible.length;
    $('.pager').hidden = !visible.length;
    $('#tariffs').hidden = !visible.length;
  }

  function pickScope(value) {
    scope = value;
    for (const button of $('#scopes').children)
      button.setAttribute('aria-pressed', String(button.dataset.scope === scope));
    filter();
  }

  // Price links, search and sorting work even if both data requests fail.
  for (const button of $('#scopes').children)
    button.onclick = () => pickScope(button.dataset.scope);
  search.oninput = sort.onchange = () => filter();
  $('#more').onclick = () => { limit += 15; filter(false); };
  $('#show-all').onclick = () => { limit = rows.length; filter(false); };
  $('#reset').onclick = () => {
    search.value = '';
    sort.value = 'featured';
    duration.value = '1';
    if (activeData) recalculate();
    pickScope('');
    search.focus();
  };
  $('.key a').onclick = () => { $('#method').open = true; };
  if (location.hash === '#method') $('#method').open = true;
  duration.disabled = true;
  $('#scopes').hidden = $('.tools').hidden = false;
  filter();

  function planSize(mb) {
    if (mb === null) return unlimited;
    return mb < 1024 ? mb + t(' МБ', ' MB') : fmt.format(mb / 1024) + ' ' + gb;
  }
  function priceOrder(a, b) {
    return a.price_rub - b.price_rub || b.days - a.days ||
      Number(b.scope === 'country') - Number(a.scope === 'country');
  }
  function renderDetails() {
    const plans = selected.plans.filter(p => (!zone.value || p.scope === zone.value) &&
      (!size.value || String(p.data_mb) === size.value));
    const unitPrice = p => p.price_per_gb_rub ?? Infinity;
    plans.sort((a, b) => {
      if (planSort.value === 'unit') return unitPrice(a) - unitPrice(b) || priceOrder(a, b);
      if (planSort.value === 'days') return b.max_days - a.max_days || priceOrder(a, b);
      return priceOrder(a, b);
    });
    const minimum = Number(duration.value);
    $('#plan-info').textContent = t('Тарифов', 'Plans') + ' · ' + plans.length + ' / ' + selected.plans.length
      + (minimum > 1 ? ' · ' + duration.selectedOptions[0].textContent : '')
      + ' · ' + checked.textContent;
    const fragment = document.createDocumentFragment();
    if (!plans.length) fragment.append(element('p', t('Измените объём или зону покрытия.', 'Try another allowance or coverage area.')));
    for (const p of plans) {
      const row = document.createElement('div');
      const isDay = p.billing_unit === 'day';
      const title = document.createElement('a');
      title.href = p.url;
      title.append(element('strong', planSize(p.data_mb) + ' · ' +
        (isDay ? p.min_days + '–' + days(p.max_days) : days(p.days))),
        element('b', money(p.price_rub) + (isDay ? t('/сутки', '/day') : '') + ' ↗'));
      row.append(title);
      const name = byName.get(p.destination).label;
      const terms = [name];
      if (isDay) {
        if (p.daily_high_speed_gb) terms.push(p.daily_high_speed_gb + ' ' + gb + ' ' + daily +
          t(' на полной скорости', ' at full speed'));
        if (p.reduced_mbps) terms.push(t('далее ', 'then ') + p.reduced_mbps + t(' Мбит/с', ' Mbps'));
      } else terms.push(money(p.price_per_gb_rub) + '/' + gb);
      row.append(element('p', terms.join(' · ')));
      if (p.scope === 'country') {
        if (p.operators) row.append(element('small', p.operators));
      } else {
        const info = document.createElement('details');
        const countries = p.coverage_codes.split(' ').map(c => byCode.get(c)?.label || c);
        info.append(element('summary', t('Покрытие', 'Coverage') + ' · ' + countries.length),
          element('p', countries.join(', ')));
        if (p.operators) info.append(element('small', t('Сети пакета · ', 'Plan networks · ') + p.operators));
        row.append(info);
      }
      fragment.append(row);
    }
    $('#plan-list').replaceChildren(fragment);
    $('#plan-list').scrollTop = 0;
  }

  function openPlans(row) {
    selected = row;
    $('#plan-title').textContent = row.label;
    const sizes = [...new Set(row.plans.map(p => p.data_mb))].sort((a, b) => (a ?? Infinity) - (b ?? Infinity));
    size.replaceChildren(new Option(t('Все объёмы', 'All sizes'), ''),
      ...sizes.map(mb => new Option(planSize(mb), String(mb))));
    zone.value = '';
    zone.hidden = row.scope !== 'country';
    for (const opt of zone.options) opt.disabled = !!opt.value && !row.plans.some(p => p.scope === opt.value);
    planSort.value = 'price';
    renderDetails();
    modal.showModal();
  }
  size.onchange = zone.onchange = planSort.onchange = renderDetails;
  $('#close').onclick = () => modal.close();
  modal.onclick = event => {
    if (event.target === modal) {
      const rect = modal.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right ||
          event.clientY < rect.top || event.clientY > rect.bottom) modal.close();
    }
  };

  function updateCell(row, column, p) {
    const cell = row.tr.cells[column];
    if (!p) {
      cell.textContent = '—';
      delete cell.dataset.price;
      return;
    }
    const a = document.createElement('a');
    a.href = p.url;
    a.title = byName.get(p.destination).label;
    const value = element('b', money(p.price_rub));
    if (row.code && p.scope !== 'country') value.append(element('sup', '*'));
    a.append(value, element('small', p.data_mb ? days(p.days) : daily));
    cell.replaceChildren(a);
    cell.dataset.price = p.price_rub;
  }
  function recalculate() {
    const min = Number(duration.value);
    for (const row of rows) {
      row.plans = row.all.filter(p => (p.billing_unit === 'day' ? p.max_days : p.days) >= min);
      row.button.querySelector('span').textContent = row.plans.length;
      const best = new Map();
      for (const p of row.plans) {
        const other = best.get(p.data_gb);
        if (!other || priceOrder(p, other) < 0) best.set(p.data_gb, p);
      }
      [1, 3, 5, 10, 20].forEach((gb, i) => updateCell(row, i + 1, best.get(gb)));
      row.tr.cells[6].textContent = best.has(10) ? money(best.get(10).price_per_gb_rub) : '—';
      updateCell(row, 7, best.get(null));
    }
  }
  duration.onchange = () => { recalculate(); filter(); };

  // Reject incomplete or incompatible refreshes before changing the rendered snapshot.
  function prepare(data) {
    if (data.schema_version !== '1.0.0' || data.count !== data.plans.length ||
        !Number.isFinite(Date.parse(data.checked_at)) || Date.parse(data.checked_at) < Date.parse(checked.dateTime))
      throw Error('Invalid feed version');
    const groups = new Map(rows.map(r => [r, []]));
    const seen = new Set();
    const primary = new Set();
    const positive = n => Number.isFinite(n) && n > 0;
    for (const p of data.plans) {
      const row = byName.get(p.destination);
      if (!row || row.scope !== p.scope || !p.plan_id || seen.has(p.plan_id) ||
          p.checked_at !== data.checked_at || !/^https:\/\/esimtotrip\.com\/products\/[a-z0-9-]+$/.test(p.url) ||
          !positive(p.price_rub) || !positive(p.days) || !positive(p.max_days) ||
          !(p.data_type === 'fixed' && p.billing_unit === 'plan' && positive(p.data_mb) &&
            p.data_gb === p.data_mb / 1024 && positive(p.price_per_gb_rub) && p.total_rub === p.price_rub ||
            p.data_type === 'unlimited' && p.billing_unit === 'day' && p.data_mb === null && p.data_gb === null))
        throw Error('Unsupported plan');
      seen.add(p.plan_id);
      primary.add(row);
      groups.get(row).push(p);
      if (row.code) {
        if (p.coverage_codes !== row.code) throw Error('Invalid country');
      } else {
        for (const code of new Set(p.coverage_codes.split(' '))) groups.get(byCode.get(code)).push(p);
      }
    }
    if (primary.size !== rows.length) throw Error('Incomplete destinations');
    return groups;
  }

  function useData(data, groups) {
    const refresh = data.checked_at !== checked.dateTime;
    for (const [row, plans] of groups) {
      row.plans = row.all = plans;
      row.button.onclick = () => openPlans(row);
      row.button.hidden = false;
    }
    activeData = true;
    duration.disabled = false;
    if (refresh) {
      const iso = new Date(data.checked_at).toISOString();
      checked.dateTime = data.checked_at;
      checked.textContent = iso.slice(0, 10).split('-').reverse().join('.') + ' · ' + iso.slice(11, 16) + ' UTC';
      $('#plan-count').textContent = fmt.format(data.count);
      if (!en) {
        const plural = new Intl.PluralRules('ru').select(data.count);
        $('#plan-label').textContent = {one: 'тариф', few: 'тарифа', many: 'тарифов'}[plural];
      }
    }
    if (refresh || duration.value !== '1') {
      recalculate();
      filter(false);
    }
  }

  async function load(source, archived) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(source, {signal: controller.signal, credentials: 'omit'});
      if (!response.ok || response.headers.get('X-Data-Stale') === 'true') throw Error('No data');
      if (!archived) return await response.json();
      const blob = await response.blob();
      // Some static hosts already decode gzip when serving a .gz file.
      if (new Uint8Array(await blob.slice(0, 1).arrayBuffer())[0] !== 31) return JSON.parse(await blob.text());
      return await new Response(blob.stream().pipeThrough(new DecompressionStream('gzip'))).json();
    } finally { clearTimeout(timer); }
  }

  async function start() {
    const note = $('#feed-note');
    // Load the same-origin archive first, so slow third-party requests never block the controls.
    try {
      const data = await load(backup, true);
      useData(data, prepare(data));
    } catch { /* The public JSON feed also supports browsers without DecompressionStream. */ }
    try {
      const data = await load(feed, false);
      const groups = prepare(data);
      if (modal.open) await new Promise(resolve => modal.addEventListener('close', resolve, {once: true}));
      useData(data, groups);
    } catch {
      note.textContent = activeData
        ? t('Свежая выгрузка недоступна. Показаны цены из архива на указанную дату.',
            'The current feed is unavailable. Showing the dated archive.')
        : t('Показаны архивные цены. Все тарифы доступны по ссылкам направлений.',
            'Showing archived prices. Use destination links to see all plans.');
    }
  }
  start();
})();
