"""Offline price index. Keep release data distinct from the optional live feed."""
from collections import Counter, defaultdict
from datetime import datetime
from html import escape
from pathlib import Path
import gzip
import hashlib
import json
import unicodedata

ROOT = Path(__file__).resolve().parent
SITE = 'https://esimtotrip.com'
SIZES = (1, 3, 5, 10, 20)
SHA256 = '37a8dc7f763301de1f032e51314a447e15b7ee97a87f46bb9c2a8a1d3fe9409e'


def snapshot():
    data = gzip.decompress((ROOT / 'assets/prices.json.gz').read_bytes())
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('Unexpected price release. Check SHA256SUMS in travel-esim-prices.')
    return json.loads(data)


def groups(plans):
    """Multi-country plans belong to one primary destination and each covered country."""
    by_name = defaultdict(list)
    by_code = {}
    for plan in plans:
        by_name[plan['destination']].append(plan)
        if plan['scope'] == 'country':
            by_code[plan['coverage_codes']] = plan['destination']
    for plan in plans:
        if plan['scope'] != 'country':
            for code in plan['coverage_codes'].split():
                by_name[by_code[code]].append(plan)
    return by_name


def best(plans, size):
    pool = (p for p in plans if p['data_gb'] == size)
    return min(pool, key=lambda p: (p['price_rub'], -p['days'], p['scope'] != 'country'), default=None)


def flag(code, scope):
    if scope == 'country':
        return ''.join(chr(127397 + ord(c)) for c in code)
    return '🌐' if scope == 'global' else '🗺️'


def render_catalog(data, en, svg):
    def t(ru, eng):
        return eng if en else ru

    def num(value):
        raw = f'{value:,.2f}'.rstrip('0').rstrip('.')
        return raw if en else raw.replace(',', ' ').replace('.', ',')

    def money(value):
        return num(value) + ' ₽'

    def label(name):
        return meta[name]['en'] if en else name

    def order(name):
        key = unicodedata.normalize('NFD', label(name).lower().replace('ё', 'е'))
        return meta[name].get('rank', 999), ''.join(c for c in key if not unicodedata.combining(c))

    def offer(plan, column, local):
        if not plan:
            return f'<td data-label="{column}">—</td>'
        price = plan['price_rub']
        note = (f'{plan["days"]} {t("дн.", "d")}' if plan['data_mb']
                else t('в сутки', 'per day'))
        mark = '<sup>*</sup>' if local and plan['scope'] != 'country' else ''
        return (f'<td data-label="{column}" data-price="{price}"><a href="{escape(plan["url"])}" '
                f'title="{escape(label(plan["destination"]))}"><b>{money(price)}{mark}</b>'
                f'<small>{note}</small></a></td>')

    meta = json.loads((ROOT / 'destinations.json').read_text(encoding='utf-8'))
    plans = data['plans']
    index = groups(plans)
    scopes = {p['destination']: p['scope'] for p in plans}
    counts = Counter(scopes.values())
    if set(meta) != set(index):
        raise ValueError('Update destinations.json to match the release')
    checked = datetime.fromisoformat(data['checked_at'].replace('Z', '+00:00'))
    gb = t('ГБ', 'GB')
    unlimited = t('Безлимит', 'Unlimited')
    unit = t('За ГБ', 'Per GB')
    columns = [f'{size} {gb}' for size in SIZES]
    headings = ''.join(f'<th scope="col">{col}</th>' for col in columns)
    rows = []
    for name in sorted(index, key=order):
        group = index[name]
        info = meta[name]
        scope = scopes[name]
        local = scope == 'country'
        code = group[0]['coverage_codes'] if local else ''
        search = ' | '.join([name, info['en'], info['path'].split('/')[-1].removesuffix('-esim'), *info['aliases']])
        heading = escape(label(name))
        fixed = [best(group, size) for size in SIZES]
        ten = fixed[SIZES.index(10)]
        cells = ''.join(offer(p, col, local) for p, col in zip(fixed, columns))
        per_gb = money(ten['price_per_gb_rub']) if ten else '—'
        cells += f'<td data-label="{unit} · 10 {gb}" class="unit">{per_gb}</td>'
        cells += offer(best(group, None), unlimited, local)
        rows.append(f"""<tr data-scope="{scope}" data-name="{escape(name)}" data-code="{code}" data-search="{escape(search)}">
<th scope="row"><a href="{SITE}{escape(info["path"])}"><span aria-hidden="true">{flag(code, scope)}</span><span>{heading}</span>{svg("arrow")}</a></th>
{cells}<td class="expand"><button hidden aria-haspopup="dialog" aria-label="{t('Все тарифы', 'All plans')} · {heading}">{t('Все','All')} <span>{len(group)}</span>{svg('chevron')}</button></td></tr>""")

    tabs = ''.join(f'<button type="button" data-scope="{key}" aria-pressed="{str(not key).lower()}">{title} <span>{count}</span></button>'
                   for key, title, count in [
                       ('', t('Все', 'All'), len(index)), ('country', t('Страны', 'Countries'), counts['country']),
                       ('region', t('Регионы', 'Regions'), counts['region']), ('global', t('Мир', 'Global'), counts['global'])])
    durations = ''.join(f'<option value="{n}">{t("От", "At least")} {n} {t("дн.", "days")}</option>' for n in (3, 5, 7, 10, 14, 21, 30, 60, 90))
    sorting = ''.join(f'<option value="{i}">{t("Дешевле", "Lowest price")} · {col}</option>'
                      for i, col in enumerate(columns + [unit, unlimited]))
    entries = '\n'.join(rows)
    return f"""
<div class="intro" id="catalog">
<h1>{t('Каталог тарифов eSIM','Travel eSIM plans')}</h1>
<p><strong id="plan-count">{num(len(plans))}</strong> <span id="plan-label">{t('тарифа','plans')}</span> {t('для 197 стран, 35 регионов и всего мира','for 197 countries, 35 regions and global travel')}</p>
<div class="asof">{svg('calendar')}<time id="checked" datetime="{data['checked_at']}">{checked:%d.%m.%Y · %H:%M} UTC</time>
<a href="{SITE}/data">{t('Источник цен','Price source')}{svg("arrow")}</a></div>
<p id="feed-note" role="status"></p>
<img width="323" height="164" alt="" src="{t('','../')}assets/travel.svg">
</div>
<div class="index">
<div id="scopes" role="group" aria-label="{t('Зона покрытия','Coverage')}" hidden>{tabs}</div>
<div class="sheet">
<div class="tools" hidden>
<label class="query">{svg('search')}<input type="search" id="query" aria-label="{t('Поиск по стране, городу или региону','Find a country, city or region')}" placeholder="{t('Страна, город, регион','Country, city, region')}" autocomplete="off"></label>
<label>{svg('calendar')}<select id="duration" aria-label="{t('Срок действия','Validity')}"><option value="1">{t('Любой срок','Any validity')}</option>{durations}</select></label>
<label>{svg('sort')}<select id="sort" aria-label="{t('Порядок направлений','Sort destinations')}"><option value="featured">{t('По умолчанию','Featured first')}</option><option value="abc">{t('По алфавиту','Alphabetical')}</option>{sorting}</select></label>
</div>
<table id="tariffs">
<caption class="sr-only">{t('Минимальные цены по направлениям в рублях и срок действия пакета','Lowest prices by destination in RUB and plan validity')}</caption>
<thead><tr><th scope="col">{t('Направление','Destination')}</th>{headings}<th scope="col">{unit}<small>{t('в 10 ГБ','in 10 GB')}</small></th><th scope="col">{unlimited}</th><th scope="col" class="expand">{t('Тарифы','Plans')}</th></tr></thead>
<tbody>{entries}</tbody></table>
<div class="empty" hidden><b>{t('Нет подходящих направлений','No matching destinations')}</b><button type="button" id="reset">{t('Сбросить фильтры','Clear filters')}</button></div>
<div class="pager" hidden><span id="results" role="status"></span><button id="more">{t('Показать ещё','Show next')} <span>15</span>{svg('down')}</button><button id="show-all">{t('Показать все','Show all')}</button></div>
</div>
<p class="key">{t('Минимальная цена за каждый объём. Звёздочка (*) в строке страны означает, что пакет действует и в других странах.','Lowest price for each exact allowance. An asterisk (*) in a country row marks a multi-country plan.')} <a href="#method">{t('Как сравниваем','How we compare')}</a></p>
</div>
<dialog id="plans" aria-labelledby="plan-title">
<div class="dialog-top"><h2 id="plan-title"></h2><button type="button" id="close" aria-label="{t('Закрыть','Close')}" autofocus>{svg('close')}</button></div>
<div class="detail-filters">
<select id="size" aria-label="{t('Объём трафика','Data allowance')}"></select>
<select id="zone" aria-label="{t('Тип покрытия','Plan coverage')}"><option value="">{t('Все зоны','All coverage')}</option>
<option value="country">{t('Местные','Local')}</option><option value="region">{t('Региональные','Regional')}</option><option value="global">{t('Глобальные','Global')}</option></select>
<select id="plan-sort" aria-label="{t('Порядок тарифов','Sort plans')}"><option value="price">{t('По цене','By price')}</option><option value="unit">{t('За гигабайт','Per GB')}</option><option value="days">{t('Сначала долгие','Longest first')}</option></select>
</div>
<p id="plan-info" role="status"></p><div id="plan-list"></div>
</dialog>"""
