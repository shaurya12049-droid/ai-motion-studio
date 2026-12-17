import unittest

import studio


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.path = studio.ROOT / 'projects' / 'orbit.json'
        self.data = studio.load_project(self.path)

    def test_examples(self):
        for path in (studio.ROOT / 'projects').glob('*.json'):
            self.assertTrue(studio.load_project(path)['objects'])

    def test_invalid_keyframe(self):
        self.data['objects'][0]['keys'][1]['frame'] = 0
        with self.assertRaises(ValueError):
            studio.validate_data(self.data)

    def test_fingerprint_changes(self):
        before = studio.fingerprint(self.data, 'preview')
        self.data['fps'] += 1
        self.assertNotEqual(before, studio.fingerprint(self.data, 'preview'))
        self.assertNotEqual(before, studio.fingerprint(self.data, 'final'))

    def test_incomplete_png_rejected(self):
        self.assertFalse(studio.valid_png(studio.ROOT / 'studio.py'))


if __name__ == '__main__':
    unittest.main()
