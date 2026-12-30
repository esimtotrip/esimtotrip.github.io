"""Build the bilingual plan index, reports and archived releases. Requires Python 3.9+."""
from html import escape
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json

from catalog import render_catalog, snapshot
from monthly import write_report

ROOT = Path(__file__).resolve().parent
BASE = 'https://esimtotrip.github.io/'
SITE = 'https://esimtotrip.com'
GH = 'https://github.com/esimtotrip/'
RAW = 'https://raw.githubusercontent.com/esimtotrip/'
CC = 'https://creativecommons.org/licenses/by/4.0/'
STUDY = '001-mobile-data-consumption/'
TAG = 'v2026.12.30-083102'
RESEARCH = GH + 'research/tree/001-v1.0.0/' + STUDY.rstrip('/')
PRICES = GH + 'travel-esim-prices/tree/' + TAG
ORDER_VERSION = '2026.12.30-183512'
ORDER_TAG = 'v' + ORDER_VERSION
ORDERS = GH + 'travel-esim-orders/tree/' + ORDER_TAG
ORDER_TITLE = 'Travel eSIM orders, top-ups and delivery times from eSIMtoTrip'
ORDER_RECORD = '25804935'
ORDER_MIRRORS = {
    'Hugging Face': 'https://huggingface.co/datasets/esimtotrip/travel-esim-orders',
    'Kaggle': 'https://www.kaggle.com/datasets/esimtotrip/travel-esim-orders-top-ups-and-delivery-times',
}
ORG = {'@type': 'Organization', 'name': 'eSIMtoTrip', 'url': SITE + '/'}
ICON = {
    'calendar': '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18M8 14h2m4 0h2m-8 3h2"/>',
    'search': '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
    'sort': '<path d="M7 20V4L3 8m4-4 4 4m6-4v16l4-4m-4 4-4-4"/>',
    'chevron': '<path d="m9 6 6 6-6 6"/>',
    'down': '<path d="m6 9 6 6 6-6"/>',
    'close': '<path d="m6 6 12 12M18 6 6 18"/>',
    'arrow': '<path d="M5 19 19 5M6 5h13v13"/>',
    'download': '<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
    'copy': '<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M5 16H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
    'book': '<path d="M12 6v15m0-15Q7 2 2 4v15q5-2 10 2 5-4 10-2V4q-5-2-10 2Z"/>',
    'db': '<ellipse cx="12" cy="5" rx="8.5" ry="3.4"/><path d="M3.5 5v14a8.5 3.4 0 0 0 17 0V5m0 7a8.5 3.4 0 0 1-17 0"/>',
    'git': '<path d="M9 21v-3.5c0-1 .2-1.6.8-2-3.5-.5-6-1.8-6-6.1A5 5 0 0 1 5.1 6C4.8 4.6 5 3.6 5.4 2.5c1.5 0 2.7.7 3.7 1.4A11 11 0 0 1 15 4c1.2-.9 2.2-1.4 3.7-1.5.4 1.1.6 2.1.3 3.5a5 5 0 0 1 1.3 3.4c0 4.3-2.5 5.6-6 6.1.6.4.8 1.2.8 2V21M9 19c-5 2-4.4-3.2-7-3.2"/>'
}

def svg(k):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" class="icon">{ICON[k]}</svg>'

MIRRORS = {
    'mobile-data': (
        'https://huggingface.co/datasets/esimtotrip/travel-mobile-data-consumption',
        'https://www.kaggle.com/datasets/esimtotrip/mobile-data-consumption-while-travelling',
    ),
    'prices': (
        'https://huggingface.co/datasets/esimtotrip/travel-esim-prices',
        'https://www.kaggle.com/datasets/esimtotrip/travel-esim-retail-prices-by-destination',
    ),
    'orders': tuple(ORDER_MIRRORS.values()),
}

def dataset(key, title, description, rec, version, code, folder, names):
    files = []
    for file in names:
        ext = file.split('.')[-1]
        mime = {'csv': 'text/csv','json':'application/json','xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}[ext]
        files.append({'@type':'DataDownload','name':file,'encodingFormat':mime,'contentUrl':RAW+folder+file})
    return {'@type':'Dataset','@id':BASE+'#'+key,'url':BASE+'#'+key,'name':title,
            'description':description,'creator':ORG,'datePublished':'2026-12-30','license':CC,
            'version':version,'identifier':'https://doi.org/10.5281/zenodo.'+rec if rec else code,
            'sameAs':(['https://zenodo.org/records/'+rec] if rec else []) + list(MIRRORS[key]),'isAccessibleForFree':True,
            'isBasedOn':code,'distribution':files}

def order_snapshot():
    data = json.loads((ROOT / 'assets/orders.json').read_text(encoding='utf-8'))
    if (data['orders'] != data['esimOrders'] + data['topUps'] or
            data['profiles'] != data['esimOrders'] - data['multiProfileOrders'] + data['multiProfileEsims'] or
            datetime.fromisoformat(data['asOf'].replace('Z', '+00:00')).strftime('%Y.%m.%d-%H%M%S') != ORDER_VERSION):
        raise ValueError('Inconsistent order release')
    return data

def render(en, prices):
    def t(ru,eng):
        return eng if en else ru
    def number(v):
        return f'{v:,}' if en else f'{v:,}'.replace(',',' ')
    lang=t('ru','en')
    url=BASE+t('','en/')
    asset=t('','../')+'assets/'
    title=t('Каталог тарифов eSIM и открытые данные','Travel eSIM plans and open data')
    intro=t('Сравните цены eSIMtoTrip на 1, 3, 5, 10 и 20 ГБ и безлимитные тарифы для 197 стран.','Compare eSIMtoTrip prices for 1, 3, 5, 10 and 20 GB and unlimited plans across 197 countries.')
    a=dataset('mobile-data',t('Сколько интернета нужно в поездке?','How much data do you need on a trip?'),
        t('1 533 сценария расхода и 567 расчётов времени просмотра видео. Все значения получены по формулам.','1,533 usage scenarios and 567 video time limits. These are modelled estimates for one traveller.'),
        '25793377','1.0.0',RESEARCH,'research/001-v1.0.0/'+STUDY,['scenarios.csv','scenarios.json','limits.csv','limits.json'])
    b=dataset('prices',t('Цены на туристические eSIM по направлениям','Travel eSIM prices by destination'),
        t('7 343 тарифа eSIMtoTrip для 197 стран и 36 региональных и глобальных направлений. Цены в рублях до скидок.','7,343 eSIMtoTrip plans across 197 local markets and 36 regional or global destinations. Prices in RUB before discounts.'),
        '25793458',TAG[1:],PRICES,'travel-esim-prices/'+TAG+'/data/',['esim-prices.csv','esim-prices.json','esim-prices.xlsx'])
    orders = order_snapshot()
    c = dataset('orders', t('Заказы, пополнения и сроки выдачи eSIM', ORDER_TITLE),
        t('С 8 сентября по 30 декабря 2026 года eSIMtoTrip выполнил {orders} заказ, включая {topUps} пополнения. Из {profiles} выданных eSIM на {multiProfileOrders} заказов с несколькими картами пришлось {multiProfileEsims} eSIM. Медианное время от оформления заказа до выдачи всех карт составило {medianSec} секунд.',
          'From 8 September to 30 December 2026, eSIMtoTrip fulfilled {orders} orders, including {topUps} top-ups. Of the {profiles} eSIMs issued, {multiProfileEsims} came from {multiProfileOrders} orders for multiple cards. The median time to deliver every eSIM in an order was {medianSec} seconds.').format(**orders, **orders['sales']['delivery']),
        ORDER_RECORD, ORDER_VERSION, ORDERS, 'travel-esim-orders/'+ORDER_TAG+'/data/',
        ['summary.csv','orders.json','demand.csv','order_times.csv','profile_rankings.csv','weekly.csv'])
    c['temporalCoverage'] = orders['from'] + '/' + orders['through']
    c['variableMeasured'] = [t('Заказы', 'Orders'), t('Выданные eSIM', 'Issued eSIMs'), t('Пополнения', 'Top-ups'),
                             t('Время выдачи eSIM', 'eSIM delivery time')]
    if not c['sameAs']:
        del c['sameAs']
    catalog={'@context':'https://schema.org','@type':'DataCatalog','name':'eSIMtoTrip · '+title,'url':url,
             'inLanguage':lang,'description':intro,'publisher':ORG,'dataset':[a,b,c]}
    for item in (a,b,c):
        item['url']=url+'#'+item['url'].split('#')[1]
    def fileline(obj,label,prefix):
        links=''
        for data in obj['distribution']:
            if not data['name'].startswith(prefix): continue
            ext=data['name'].split('.')[-1].upper()
            links+=f'<a class="file" aria-label="{label} · {ext}" href="{data["contentUrl"]}">{svg("download")}{ext}</a>'
        return f'<div class="files"><span>{label}</span><div>{links}</div></div>'
    def order_card():
        def moscow(iso):
            dt = datetime.fromisoformat(iso.replace('Z', '+00:00'))
            return dt.astimezone(timezone(timedelta(hours=3))).strftime('%H:%M')
        share = 100 * orders['topUps'] / orders['orders']
        pct = f'{share:.1f}%' if en else f'{share:.1f}'.replace('.', ',') + ' %'
        label = t('На пополнения пришлось {pct} заказов.', 'Top-ups made up {pct} of orders.').format(pct=pct)
        issued = moscow(orders['asOf'])
        topped = moscow(orders['topUpsAsOf'])
        note = t(f'Выдачи учтены до {issued} МСК, пополнения до {topped} МСК.',
                 f'Figures cover eSIMs issued through {issued} and top-ups completed through {topped}, Moscow time.')
        summary = fileline(c, t('Сводка','Summary'), ('summary.', 'orders.'))
        tables = t('Все таблицы CSV','All CSV tables')
        links = {'GitHub': ORDERS}
        if ORDER_RECORD:
            links['Zenodo'] = 'https://zenodo.org/records/' + ORDER_RECORD
        links.update(ORDER_MIRRORS)
        links[t('Описание полей', 'Field guide')] = ORDERS.replace('/tree/', '/blob/') + '/FIELDS.md'
        links[t('Текущий JSON', 'Live JSON')] = SITE + '/esimtotrip-orders.json'
        links[t('Статистика на сайте', 'Live statistics')] = SITE + '/data#statistics'
        refs = ''.join(f'<a href="{href}">{name} {svg("arrow")}</a>' for name, href in links.items())
        publisher = 'Zenodo' if ORDER_RECORD else 'GitHub'
        ident = c['identifier']
        cite = escape(f'eSIMtoTrip. (2026). {ORDER_TITLE} (Version {ORDER_VERSION}) [Data set]. {publisher}. {ident}')
        ref = 'DOI ' + ident.removeprefix('https://doi.org/') if ORDER_RECORD else ORDER_TAG
        return f"""<article id="orders"><div class="tab">{svg('db')}{t('Статистика заказов','Order statistics')}</div>
        <div class="paper"><div class="stamp"><time datetime="{orders['through']}">{t('30 декабря 2026','30 December 2026')}</time><span>{ORDER_VERSION}</span></div>
        <h2>{c['name']}</h2><p class="desc">{c['description']}</p>
        <div class="order-grid"><figure><figcaption>{label}</figcaption>
        <div class="split"><div class="ring" style="--new:{100-share:.4f}%"><strong>{orders['orders']}<small>{t('заказ','orders')}</small></strong></div>
        <ul><li><i></i>{t('На новые eSIM','New eSIM orders')}<b>{orders['esimOrders']}</b></li>
        <li><i></i>{t('Пополнения','Top-ups')}<b>{orders['topUps']}</b></li></ul></div>
        <p>{note}</p></figure>
        <div><div class="downloads">{summary}<div class="files"><span>{t('Выпуск','Release')}</span><a href="{ORDERS}/data">{tables}{svg('arrow')}</a></div></div>
        <div class="sources">{refs}</div>
        <div class="cite"><a href="{ident}">{ref}</a><button hidden data-cite="{cite}">{svg('copy')}<span>{t('Цитировать','Cite')}</span></button></div>
        </div></div></div></article>"""
    def actions(obj):
        study=obj is a
        repo=obj['isBasedOn']
        doi=obj['identifier']
        name='Mobile data consumption while travelling: 1,533 scenarios and 567 video time limits' if study else 'Travel eSIM retail prices by destination from eSIMtoTrip'
        cite=escape(f'eSIMtoTrip. (2026). {name} (Version {obj["version"]}) [Data set]. Zenodo. {doi}',quote=True)
        resource=SITE+('/kalkulyator-interneta-v-poezdke#calc' if study else '/countries')
        source=SITE+('/research/mobile-data-consumption' if study else '/data')
        source_label=t('Методика и результаты','Study results') if study else t('Открытые данные','Open data')
        info=t('Методика','Methods') if study else t('Описание полей','Field guide')
        ref=repo.replace('/tree/','/blob/')+('/README'+t('','.en')+'.md' if study else '/FIELDS.md')
        site=t('Калькулятор','Calculator') if study else t('Направления','Destinations')
        zenodo, huggingface, kaggle = obj['sameAs']
        return f"""<div class="sources"><a href="{repo}">{svg('git')}GitHub</a><a href="{zenodo}">Zenodo {svg('arrow')}</a>
        <a href="{huggingface}">Hugging Face {svg('arrow')}</a><a href="{kaggle}">Kaggle {svg('arrow')}</a>
        <a href="{ref}">{info}</a><a href="{resource}">{site} {svg('arrow')}</a>
        <a class="primary-source" href="{source}">{source_label} {svg('arrow')}</a></div>
        <div class="cite"><a href="{doi}">DOI {doi.removeprefix("https://doi.org/")}</a><button hidden data-cite="{cite}">{svg('copy')}<span>{t('Цитировать','Cite')}</span></button></div>"""
    def card(obj):
        study=obj is a
        if study:
            header=t('Исследование № 001','Study 001')
            links=fileline(a,t('Сценарии','Scenarios'),'scenarios')+fileline(a,t('Лимиты видео','Video limits'),'limits')
            bars=''
            for day in (3,5,7,10,14):
                mins=(5000-500-day*320)*60//1500
                bars+=f'<div class="bar" style="--h:{mins/141:.4f}"><b>{mins}</b><i></i><span>{day} {t("дн.","days")}</span></div>'
            chart=f"""<figure><figcaption>{t('Минуты видео за поездку с пакетом 5 ГБ','Video minutes per trip on a 5 GB plan')}</figcaption>
            <div class="bars">{bars}</div><p>{t('320 МБ/день на другие задачи, видео 1,5 ГБ/ч, запас 500 МБ.','320 MB/day for other use, video at 1.5 GB/h, 500 MB reserve.')}</p></figure>"""
        else:
            header=t('Открытые данные','Open data')
            links=fileline(b,t('Тарифы','Prices'),'esim')+f'<div class="files"><span>{t("Версия","Release")}</span><a href="{PRICES.replace("/tree/","/blob/")}/SNAPSHOT.md">{b["version"]} {svg("arrow")}</a></div>'
            legend=''.join(f'<li><i></i>{label}<b>{number(v)}</b></li>' for label,v in [(t('Местные','Local'),6695),(t('Региональные','Regional'),619),(t('Глобальные','Global'),29)])
            chart=f"""<figure><figcaption>{t('Тарифы по зоне покрытия','Plans by coverage')}</figcaption>
            <div class="split"><div class="ring"><strong>{number(7343)}</strong></div><ul>{legend}</ul></div>
            <p>{t('Каждый тариф учтён один раз, даже если работает в нескольких странах.','Each plan counts once, even when it covers multiple countries.')}</p></figure>"""
        return f"""<article id="{obj['@id'].split('#')[1]}"><div class="tab">{svg('book' if study else 'db')}{header}</div>
        <div class="paper"><div class="stamp"><time datetime="2026-12-30">{t('30 декабря 2026','30 December 2026')}</time><span>{'v1.0.0' if study else t('Срез цен','Snapshot')}</span></div>
        <h2>{obj['name']}</h2><p class="desc">{obj['description']}</p>
        {chart}<div class="downloads">{links}</div>{actions(obj)}</div></article>"""
    text=f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} eSIMtoTrip</title>
<meta name="description" content="{intro} {t('Методика, таблицы CSV, JSON и XLSX, исходный код и DOI.','Methods, CSV, JSON and XLSX tables, source code and DOIs.')}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="ru" href="{BASE}">
<link rel="alternate" hreflang="en" href="{BASE}en/">
<link rel="alternate" hreflang="x-default" href="{BASE}">
<meta property="og:title" content="{title} eSIMtoTrip">
<meta property="og:type" content="website">
<meta property="og:description" content="{intro}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/esimtotrip_logo.png">
<meta name="theme-color" content="#fffaf0">
<link rel="icon" href="{asset}app-icon.svg">
<link rel="stylesheet" href="{asset}site.css">
<link rel="stylesheet" href="{asset}catalog.css">
<script defer src="{asset}catalog.js"></script>
<script type="application/ld+json">{json.dumps(catalog,ensure_ascii=False,separators=(',',':'))}</script>
<script defer src="{asset}cite.js"></script>
</head>
<body><header><div class="wrap top"><a href="{SITE}/"><img src="{asset}esimtotrip_logo.png" width="2073" height="407" alt="eSIMtoTrip"></a>
<div class="shortcuts"><a href="#catalog">{t('Тарифы','Plans')}</a><a href="2026-12/">{t('Отчёт за декабрь','December report')}</a><a href="#research">{t('Данные','Data')}</a></div>
<nav aria-label="{t('Язык','Language')}"><a lang="ru" href="{t('./','../')}" {'aria-current="page"' if not en else ''}>RU</a><a lang="en" href="{t('en/','./')}" {'aria-current="page"' if en else ''}>EN</a></nav>
<a class="home" href="{SITE}/">esimtotrip.com {svg('arrow')}</a></div></header>
<main class="wrap">{render_catalog(prices,en,svg)}
<details id="method"><summary>{t('Как мы сравниваем цены','How we compare prices')}</summary>
<p>{t('Для каждой страны берём все тарифы, в покрытие которых она входит. Для региона и всего мира учитываем только пакеты самого направления. Каждый тариф учитываем один раз в общем числе, даже если он подходит сразу для нескольких стран.','Country rows include every plan that covers the country. Regional and global rows show only plans for that destination. Each plan counts once in the overall total, even if it covers several countries.')}</p>
<p>{t('Для каждого объёма выбираем самый дешёвый пакет с подходящим сроком. При равной цене показываем более долгий. Цена за гигабайт равна цене пакета на 10 ГБ, делённой на 10. Безлимит сравниваем по цене за сутки. Лимиты на полной скорости указаны в списке тарифов. Прочерк означает, что предложения нет.','For each exact allowance we show the lowest qualifying price. Ties favour longer validity. Per-GB cost is the 10 GB price divided by ten. Unlimited plans are compared by daily rate. See the plan list for high-speed limits. A dash means no matching offer.')}</p>
<p>{t('Цены eSIMtoTrip указаны в рублях до скидок на момент выгрузки. Условия могут измениться. Нажмите на цену, чтобы открыть карточку тарифа.','Prices are from eSIMtoTrip in RUB before discounts at the stated time. Terms may change. Select a price to open the source plan.')}</p>
<p><a href="{SITE}/data">{t('Текущая выгрузка','Current data')}</a> · <a href="{SITE}/feeds/esim-prices.json">JSON</a> · <a href="{SITE}/feeds/esim-prices.csv">CSV</a> · <a href="{SITE}/feeds/esim-prices.xlsx">XLSX</a> · <a href="{CC}">CC BY 4.0</a></p></details>
<h2 id="research">{t('Исследования и открытые данные','Research and open data')}</h2>
<a class="report-link" href="2026-12/">{svg('book')}<span>{t('Декабрь 2026','December 2026')}</span><strong>{t('Где 20 ГБ стоили дешевле 10 ГБ?','Where did 20 GB cost less than 10 GB?')}</strong>{svg('chevron')}</a>
<div class="catalog">{card(a)}{card(b)}{order_card()}</div>
<section><h2>{t('Как использовать данные','How to reuse the data')}</h2>
<p>{t('Для ссылки на конкретный выпуск нажмите «Цитировать». Укажите eSIMtoTrip, DOI версии и лицензию','Select “Cite” to copy a release citation. Credit eSIMtoTrip and include the version DOI and the')} <a href="{CC}">CC BY 4.0</a>{t('. Если меняли данные, опишите изменения. Код расчётов доступен по лицензии',' license. Describe any changes. The calculation code is available under the')} <a href="{GH}research/blob/001-v1.0.0/LICENSES/MIT.txt">MIT</a>{t('.',' license.')}</p>
<p>{t('eSIMtoTrip продаёт туристические eSIM. Цены отражают ассортимент одного продавца на дату выгрузки. В модели расхода нет персональных данных абонентов.','eSIMtoTrip sells travel eSIMs. Prices describe a single retailer on the snapshot date. The usage model contains no subscriber data.')}</p></section>
</main>
<footer><div class="wrap bottom"><a href="{SITE}/">© 2026 eSIMtoTrip</a><a href="{GH}research">{t('Исследования','Research')}</a><a href="{GH}travel-esim-prices">{t('Тарифы','Prices')}</a><a href="{GH}esimtotrip.github.io">{svg('git')}{t('Код каталога','Catalog source')}</a></div></footer>
<p role="status" id="status"></p></body></html>
"""
    dest=ROOT/('en' if en else '')
    dest.mkdir(exist_ok=True)
    (dest/'index.html').write_text(text,encoding='utf-8')

if __name__=='__main__':
    prices = snapshot()
    render(False, prices)
    render(True, prices)
    write_report(ROOT, prices['plans'])
