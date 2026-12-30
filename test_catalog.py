"""Regression checks for the pinned December release. No network required."""
import json
import re
from hashlib import sha256
import unittest
from collections import Counter
from pathlib import Path
from statistics import median

from catalog import best, groups, snapshot
from monthly import comparable_prices
from build import ORDERS, ORDER_TAG, ORDER_VERSION, ORDER_RECORD, ORDER_MIRRORS, order_snapshot

ROOT = Path(__file__).resolve().parent


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = snapshot()['plans']
        cls.index = groups(cls.plans)
        cls.meta = json.loads((ROOT / 'destinations.json').read_text(encoding='utf-8'))

    def test_destination_index(self):
        self.assertEqual(len(self.plans), 7343)
        self.assertEqual(len({p['plan_id'] for p in self.plans}), 7343)
        self.assertEqual(len({p['url'] for p in self.plans}), 7343)
        self.assertEqual(self.meta.keys(), self.index.keys())
        self.assertEqual(len({d['path'] for d in self.meta.values()}), 233)
        scopes = {p['destination']: p['scope'] for p in self.plans}
        self.assertEqual(Counter(scopes.values()), {'country': 197, 'region': 35, 'global': 1})
        for name, info in self.meta.items():
            prefix = 'countries' if scopes[name] == 'country' else 'regions'
            self.assertTrue(info['path'].startswith('/' + prefix + '/'), name)
            self.assertTrue(info['en'])

    def test_country_coverage_uses_individual_plan_codes(self):
        for name, plans in self.index.items():
            if plans[0]['scope'] != 'country':
                self.assertTrue(all(p['destination'] == name for p in plans))
                continue
            code = plans[0]['coverage_codes']
            actual = {p['plan_id'] for p in plans}
            expected = {p['plan_id'] for p in self.plans if code in p['coverage_codes'].split()}
            self.assertEqual(len(plans), len(actual))
            self.assertEqual(actual, expected, name)

    def test_fixed_and_daily_rates(self):
        turkey = self.index['Турция']
        self.assertEqual(len(turkey), 157)
        self.assertEqual(best(turkey, 10)['price_per_gb_rub'], 72.9)
        self.assertEqual(best(turkey, 1)['price_rub'], 69)
        self.assertEqual(best([p for p in turkey if p['days'] >= 30], 1)['price_rub'], 139)
        thailand = self.index['Таиланд']
        self.assertEqual(best(thailand, 20)['scope'], 'region')
        self.assertEqual(best(thailand, None)['billing_unit'], 'day')
        self.assertEqual(best(thailand, None)['price_rub'], 219)
        self.assertIsNone(best(self.index['Азия'], 1))

    def test_tie_prefers_longer_validity_then_local(self):
        plan = best(self.index['Турция'], 1)
        longer = dict(plan, days=14)
        regional = dict(longer, scope='region')
        self.assertIs(best([plan, regional, longer], 1), longer)

    def test_december_report(self):
        prices = comparable_prices(self.plans)
        self.assertEqual(len(prices), 187)
        self.assertEqual(sum(p[20] < p[10] for p in prices.values()), 4)
        self.assertEqual(median(p[10] for p in prices.values()), 2690)

    def test_both_static_pages(self):
        for folder in (ROOT, ROOT / 'en'):
            page = (folder / 'index.html').read_text(encoding='utf-8')
            self.assertEqual(page.count('<tr data-scope='), 233)
            self.assertEqual(page.count('href="https://esimtotrip.com/products/'), 1343)
            for name in ('catalog', 'mobile-data', 'prices', 'orders', 'method', 'research'):
                self.assertIn('id="' + name + '"', page)
            self.assertTrue((folder / '2026-12/index.html').is_file())

    def test_verified_orders_release(self):
        digest = sha256((ROOT / 'assets/orders.json').read_bytes()).hexdigest()
        self.assertEqual(digest, '19ebc35061dc2fe63e9998ed2a06f50fe3635601f496b18d6598d9d012be946c')
        data = order_snapshot()
        self.assertEqual([data[k] for k in ('orders', 'topUps', 'profiles')], [761, 82, 704])
        self.assertEqual(data['multiProfileOrders'], 17)
        self.assertEqual(data['sales']['delivery']['medianSec'], 11)
        self.assertEqual(data['sales']['delivery']['n'], data['esimOrders'])
        self.assertTrue(data['orderTimesExcludeTopUps'])
        for folder in (ROOT, ROOT / 'en'):
            page = (folder / 'index.html').read_text(encoding='utf-8')
            graph = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page).group(1))
            entry, = [item for item in graph['dataset'] if item['url'].endswith('#orders')]
            self.assertEqual(entry['url'], graph['url'] + '#orders')
            self.assertEqual(entry['temporalCoverage'], '2026-09-08/2026-12-30')
            self.assertEqual(entry['version'], ORDER_VERSION)
            self.assertEqual(entry['license'], 'https://creativecommons.org/licenses/by/4.0/')
            self.assertEqual(entry['isBasedOn'], ORDERS)
            self.assertEqual({f['name'] for f in entry['distribution']}, {
                'summary.csv', 'orders.json', 'order_times.csv', 'profile_rankings.csv', 'weekly.csv', 'demand.csv'})
            for file in entry['distribution']:
                self.assertTrue(file['contentUrl'].endswith('/' + ORDER_TAG + '/data/' + file['name']))
            card = page.split('<article id="orders">')[1].split('</article>')[0]
            for text in ('21:08', '21:35', '761', '82', '704', '679', '11 с' if folder == ROOT else '11 s', 'data-cite=',
                         'https://esimtotrip.com/data#statistics', 'https://esimtotrip.com/esimtotrip-orders.json',
                         entry['identifier'], ORDERS, *entry.get('sameAs', [])):
                self.assertIn(text, card)
            self.assertTrue(set(ORDER_MIRRORS.values()) <= set(entry.get('sameAs', [])))
            for name, href in ORDER_MIRRORS.items():
                self.assertIn(f'href="{href}">{name}', card)
                self.assertIn(f'[{name}]({href})', (ROOT / 'README.md').read_text(encoding='utf-8'))
            if ORDER_RECORD:
                self.assertEqual(entry['identifier'], 'https://doi.org/10.5281/zenodo.' + ORDER_RECORD)
            else:
                self.assertNotIn('zenodo.', card)


if __name__ == '__main__':
    unittest.main()
