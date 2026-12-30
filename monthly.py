"""December 2026 price comparison from the archived eSIMtoTrip release."""
import json
from html import escape
from pathlib import Path
from statistics import median

SIZES = (5, 10, 20)
SITE = 'https://esimtotrip.com'
BASE = 'https://esimtotrip.github.io/'
RELEASE = '2026.12.30-083102'


def comparable_prices(plans):
    """One minimum total per destination and package, on a common set of markets."""
    prices = {}
    for row in plans:
        if row['checked_at'] != '2026-12-30T08:31:02.619Z':
            raise ValueError('The December report requires the archived release ' + RELEASE)
        gb = row['data_gb']
        if (row['scope'] == 'country' and row['data_type'] == 'fixed'
                and row['billing_unit'] == 'plan' and row['days'] == 30 and gb in SIZES):
            amounts = prices.setdefault(row['destination'], {})
            total = row['total_rub']
            amounts[gb] = min(amounts.get(gb, total), total)
    return {name: row for name, row in prices.items() if len(row) == len(SIZES)}


def render_report(prices, destinations, en):
    def t(ru, english):
        return english if en else ru

    def rub(value):
        formatted = f'{value:,.2f}'.rstrip('0').rstrip('.')
        if not en:
            formatted = formatted.replace(',', ' ').replace('.', ',')
        return formatted + ' ₽'

    def country(name):
        destination = destinations[name]
        label = t(name.replace(' - ', ' — '), destination['en'])
        return f'<a href="{SITE}{escape(destination["path"])}">{escape(label)}</a>'

    def difference(name):
        return prices[name][10] - prices[name][20]

    n = len(prices)
    cheaper = sorted((name for name in prices if difference(name) > 0),
                     key=difference, reverse=True)
    less_per_gb = sum(p[20] < 2 * p[10] for p in prices.values())
    lang = t('ru', 'en')
    gb = t('ГБ', 'GB')
    title = t('Где 20 ГБ стоили дешевле 10 ГБ?', 'Where did 20 GB cost less than 10 GB?')
    date = t('30 декабря 2026', '30 December 2026')
    summary = t(
        f'Сравнили местные тарифы eSIMtoTrip на 30 дней по {n} направлениям. В {less_per_gb} из них гигабайт стоил дешевле в пакете на 20 ГБ, чем на 10 ГБ. В {len(cheaper)} случаях дешевле оказался и весь пакет.',
        f'We compared local 30-day eSIMtoTrip plans across {n} destinations. In {less_per_gb} of them, 20 GB cost less per gigabyte than 10 GB. In {len(cheaper)} destinations, even the total price was lower.')
    deals = ''.join(
        f'<tr><th scope="row">{country(name)}</th><td>{rub(prices[name][10])}</td>'
        f'<td>{rub(prices[name][20])}</td><td><b>{rub(difference(name))}</b></td></tr>'
        for name in cheaper)
    stats = ''
    for size in SIZES:
        values = [p[size] for p in prices.values()]
        middle = median(values)
        stats += (f'<tr><th scope="row">{size} {gb}</th><td>{rub(min(values))} – {rub(max(values))}</td>'
                  f'<td><b>{rub(middle)}</b></td><td>{rub(middle / size)}</td></tr>')
    best = min(p[10] for p in prices.values())
    names = t(' и ', ' and ').join(country(name) for name, p in prices.items() if p[10] == best)
    canonical = BASE + t('', 'en/') + '2026-12/'
    asset = t('../', '../../') + 'assets/'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t('Цены на eSIM за декабрь 2026', 'December 2026 eSIM prices')} · {title} · eSIMtoTrip</title>
<meta name="description" content="{summary}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="ru" href="{BASE}2026-12/">
<link rel="alternate" hreflang="en" href="{BASE}en/2026-12/">
<link rel="alternate" hreflang="x-default" href="{BASE}2026-12/">
<link rel="icon" href="{asset}app-icon.svg">
<link rel="stylesheet" href="{asset}site.css">
<link rel="stylesheet" href="{asset}monthly.css">
</head>
<body>
<header><div class="wrap top">
<a href="../"><img src="{asset}esimtotrip_logo.png" width="2073" height="407" alt="eSIMtoTrip"></a>
<nav aria-label="{t('Язык', 'Language')}">
<a lang="ru" href="{t('./', '../../2026-12/')}" {t('aria-current="page"', '')}>RU</a>
<a lang="en" href="{t('../en/2026-12/', './')}" {t('', 'aria-current="page"')}>EN</a></nav>
<a class="home" href="../#prices">{t('Скачать данные', 'Download data')}</a>
</div></header>
<main class="wrap report">
<div class="intro"><a href="../#catalog">← {t('Каталог тарифов', 'Plan catalog')}</a> · <time datetime="2026-12-30">{date}</time>
<h1>{title}</h1><p>{summary}</p><img width="208" height="108" alt="" src="{asset}flight.svg"></div>
<div class="comparison">
<h2 id="deals">{t('Разница в цене за 30 дней', 'Total price difference for 30 days')}</h2>
<table aria-labelledby="deals">
<thead><tr><th scope="col">{t('Направление', 'Destination')}</th><th scope="col">10 {gb}</th><th scope="col">20 {gb}</th><th scope="col">{t('Экономия', 'Savings')}</th></tr></thead>
<tbody>{deals}</tbody></table>
</div>
<div class="comparison">
<h2 id="range">{t('Сколько стоили пакеты на 30 дней', 'How much 30-day plans cost')}</h2>
<table aria-labelledby="range">
<thead><tr><th scope="col">{t('Пакет', 'Plan')}</th><th scope="col">{t('Разброс цен', 'Price range')}</th><th scope="col">{t('Медиана', 'Median')}</th><th scope="col">{t('За 1 ГБ¹', 'Per GB¹')}</th></tr></thead>
<tbody>{stats}</tbody></table>
<p>¹ {t('Медианная цена пакета, делённая на его объём в ГБ.', 'Median plan price divided by its size in GB.')}</p>
<p>{t('Самая низкая цена за 10 ГБ', 'The lowest price for 10 GB')} — <strong>{rub(best)}</strong> ({names}).</p>
</div>
<h2>{t('Как считали', 'Method')}</h2>
<p>{t('Для каждого направления взяли минимальную цену до скидок за местный пакет ровно на 30 дней. В выборку вошли только направления, где были доступны все три объёма. При расчёте медианы каждое направление учитывали один раз. Операторы и условия связи могут отличаться.',
       'For each destination we took the lowest pre-discount price for a local plan lasting exactly 30 days. We kept only destinations with all three data allowances and counted each once in each median. Networks and service conditions may vary.')}</p>
<p>{t('Цены одного продавца на 30 декабря 2026 года, 08:31 UTC.', 'Prices from a single retailer on 30 December 2026 at 08:31 UTC.')}
<a href="../#prices">{t('Скачать данные', 'Download data')}</a> ·
<a href="https://github.com/esimtotrip/travel-esim-prices/tree/v{RELEASE}">eSIMtoTrip v{RELEASE}</a> ·
<a href="https://doi.org/10.5281/zenodo.25793458">Zenodo</a> ·
<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></p>
</main>
<footer><div class="wrap bottom"><a href="{SITE}/">© 2026 eSIMtoTrip</a>
<a href="../#catalog">{t('Каталог тарифов', 'Plan catalog')}</a>
<a href="{SITE}/data">{t('Открытые данные', 'Open data')}</a></div></footer>
</body></html>
"""


def write_report(root, plans):
    if len(plans) != 7343:
        raise ValueError('Incomplete December release')
    prices = comparable_prices(plans)
    destinations = json.loads(Path(root, 'destinations.json').read_text(encoding='utf-8'))
    for en in (False, True):
        folder = Path(root, 'en' if en else '', '2026-12')
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'index.html').write_text(render_report(prices, destinations, en), encoding='utf-8')
