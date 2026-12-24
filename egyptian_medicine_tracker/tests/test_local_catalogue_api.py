from time import perf_counter
import unittest
from unittest.mock import patch

from flask import Flask
from src.routes.medicine import medicine_bp
from src.services import catalogue_search

CAT = [2150, 2151, 2153, 15934, 15937]
MULTI = [8437, 8438]
CASES = [(q, CAT) for q in ['كتلافلام', 'كاتلافالتم', 'كاتلافام', 'كاتلافلم', 'كاتلافلام', 'Cataflam']]
CASES += [(q, MULTI) for q in ['ملتي ريلاكس', 'Multi Relax', 'MultiRelax', 'Multi-Relax']]


class LocalCatalogueTest(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(medicine_bp, url_prefix='/api')
        self.client = app.test_client()
        blocker = patch('requests.sessions.Session.request', side_effect=AssertionError('Unexpected upstream request'))
        self.http = blocker.start()
        self.addCleanup(blocker.stop)

    def get(self, q):
        return self.client.get('/api/medicines/api-search', query_string={'q': q})

    def test_reproduced_queries_and_both_controls(self):
        catalogue_search._index.cache_clear()
        timings = []
        for i, (query, expected) in enumerate(CASES):
            with self.subTest(query=query):
                start = perf_counter()
                response = self.get(query)
                elapsed = perf_counter() - start
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                self.assertEqual(payload['count'], len(expected))
                self.assertEqual([p['id'] for p in payload['products']], expected)
                timings.append(elapsed)
                print(f'{query}: {payload["count"]} results in {elapsed * 1000:.1f} ms ({"cold" if i == 0 else "warm"})')
        self.assertEqual(len(timings), 10)
        self.http.assert_not_called()
        self.assertGreater(catalogue_search._index.cache_info().hits, 0)

    def test_normalization_without_barcode_behavior(self):
        self.assertEqual([p['id'] for p in self.get('كَـتَافْلام').get_json()['products']], CAT)
        self.assertEqual([p['id'] for p in self.get('MULTI–RELAX').get_json()['products']], MULTI)
        self.assertEqual(self.get('٦٢٢٣٠٠٢٦٤١٧٠٣').get_json()['products'], [])
        payload = self.get('Cataflam').get_json()
        for result in payload['products']:
            self.assertNotIn('barcode', result)
            self.assertNotIn('barcode_valid', result)
        self.assertEqual(payload['dataset']['license'], 'CC BY 4.0')

    def test_usage_is_reviewed_and_safety_fields_are_separate(self):
        for name in ['Cataflam', 'Multi-Relax']:
            for item in self.get(name).get_json()['products']:
                self.assertTrue(item['usage_reference'].startswith('https://medlineplus.gov/'))
                self.assertEqual(item['usage'], item['medical_info']['usage'])
                for field in ('dosage', 'pregnancy_category', 'breastfeeding', 'warnings'):
                    self.assertEqual(item['medical_info'][field], '')
                self.assertIsNone(item['last_updated'])
        self.assertTrue(self.get('Panadol').get_json()['products'])
        self.assertEqual(self.get('Panadol').get_json()['products'][0]['usage'], '')

    def test_unknown_not_substituted_and_missing_snapshot_fails_closed(self):
        possible_typo = self.get('Cataflm').get_json()
        self.assertEqual(possible_typo['products'], [])
        self.assertIn('cataflam', possible_typo['suggestions'])
        self.assertEqual(self.get('unknownxyz').get_json()['products'], [])
        self.assertEqual(self.get('x' * 110).status_code, 400)
        self.assertEqual(self.get('  ').status_code, 400)
        with patch('src.services.eg_drugs_db.DB_PATH', '/unavailable-test/eg_drugs.sqlite'):
            self.assertEqual(self.get('Cataflam').status_code, 503)
        self.http.assert_not_called()

if __name__ == '__main__':
    unittest.main()
