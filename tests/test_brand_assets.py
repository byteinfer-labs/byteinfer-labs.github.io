"""Offline checks that every page points at the new brand logos and icons.

Run with: python3 -m unittest discover -s tests -v
"""
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PAGES = ['index.html', 'blaze.html', 'research/index.html', 'rune/index.html']
OLD_MARKS = ('flame-transparent.png', 'flame-nav-128.png', 'rune-favicon.svg',
             'rune-mark.svg', 'data:image/svg+xml')


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def links(self, rel):
        return [a['href'] for t, a in self.tags if t == 'link' and a.get('rel') == rel]

    def images(self):
        return [a for t, a in self.tags if t == 'img']


def resolve(page, url):
    parsed = urlsplit(url)
    if parsed.scheme or parsed.netloc:
        return None
    return (page.parent / unquote(parsed.path)).resolve()


class BrandAssets(unittest.TestCase):
    def load(self, name):
        path = ROOT / name
        return path, Page(path.read_text())

    def test_every_icon_and_image_reference_exists(self):
        for name in PAGES:
            path, page = self.load(name)
            urls = page.links('icon') + page.links('apple-touch-icon')
            urls += [a['src'] for a in page.images() if a.get('src')]
            for url in urls:
                target = resolve(path, url)
                if target is None:
                    continue
                with self.subTest(page=name, url=url):
                    self.assertTrue(target.is_relative_to(ROOT), url)
                    self.assertTrue(target.is_file(), f'missing {url}')

    def test_each_page_has_favicon_and_apple_touch_icon(self):
        for name in PAGES:
            _, page = self.load(name)
            with self.subTest(page=name):
                self.assertTrue(page.links('icon'), 'no favicon')
                self.assertEqual(len(page.links('apple-touch-icon')), 1)

    def test_favicons_match_the_product(self):
        expected = {
            'index.html': 'brand/favicon.svg',
            'research/index.html': 'brand/favicon.svg',
            'blaze.html': 'brand/blaze/blaze_app-icon.svg',
            'rune/index.html': 'rune/brand/rune_app-icon.svg',
        }
        for name, icon in expected.items():
            path, page = self.load(name)
            resolved = {resolve(path, u) for u in page.links('icon')}
            with self.subTest(page=name):
                self.assertIn((ROOT / icon).resolve(), resolved)

    def test_old_marks_are_gone(self):
        for name in PAGES:
            text = (ROOT / name).read_text()
            for old in OLD_MARKS:
                with self.subTest(page=name, old=old):
                    self.assertNotIn(old, text)

    def test_theme_variant_logos_come_in_light_dark_pairs(self):
        for name in PAGES:
            _, page = self.load(name)
            classes = [a.get('class', '').split() for a in page.images()]
            light = sum('logo-l' in c for c in classes)
            dark = sum('logo-d' in c for c in classes)
            with self.subTest(page=name):
                self.assertGreater(light, 0)
                self.assertEqual(light, dark)
            for a in page.images():
                c = a.get('class', '').split()
                if 'logo-l' in c:
                    with self.subTest(page=name, src=a['src']):
                        self.assertIn('on-light', a['src'])
                if 'logo-d' in c:
                    with self.subTest(page=name, src=a['src']):
                        self.assertIn('on-dark', a['src'])

    def test_root_favicon_ico_is_a_real_icon(self):
        data = (ROOT / 'favicon.ico').read_bytes()
        self.assertEqual(data[:4], b'\x00\x00\x01\x00')
        self.assertGreaterEqual(int.from_bytes(data[4:6], 'little'), 1)
        png = (ROOT / 'apple-touch-icon.png').read_bytes()
        self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(int.from_bytes(png[16:20], 'big'), 180)


class RuneLogoBlink(unittest.TestCase):
    LOGOS = {
        'rune/brand/rune_full_on-dark.svg': '#F4F1EC',
        'rune/brand/rune_small_on-dark.svg': '#F4F1EC',
        'rune/brand/rune_full_on-light.svg': '#111111',
        'rune/brand/rune_small_on-light.svg': '#111111',
    }

    def test_edit_pixels_and_brackets_blink_in_light_and_dark_logos(self):
        import re
        for name, colour in self.LOGOS.items():
            text = (ROOT / name).read_text()
            with self.subTest(logo=name):
                edits = re.findall(r'<(?:rect|path) class="edit"[^>]*>', text)
                self.assertEqual(len(edits), 7, 'three pixels and four brackets')
                for tag in edits:
                    self.assertIn(colour, tag)
                self.assertIn('.edit{animation:edit-blink', text)
                self.assertIn('@keyframes edit-blink', text)
                self.assertIn('prefers-reduced-motion:reduce', text)
                # Only the edit blinks: the orange letters carry no class.
                self.assertNotRegex(text, r'class="edit"[^>]*#(?:FF5A1F|C2410C)')

    def test_rune_page_shows_the_blinking_logo(self):
        text = (ROOT / 'rune/index.html').read_text()
        self.assertIn('src="brand/rune_full_on-light.svg"', text)
        self.assertIn('src="brand/rune_full_on-dark.svg"', text)


class RuneTypography(unittest.TestCase):
    def test_rune_page_loads_the_logo_typefaces(self):
        text = (ROOT / 'rune/index.html').read_text()
        self.assertIn('family=Space+Grotesk', text)
        self.assertIn('family=Inter', text)
        self.assertIn('family=JetBrains+Mono', text)
        self.assertIn('--disp:"Space Grotesk"', text)
        self.assertIn('h1,h2,h3{font-family:var(--disp)}', text)
        self.assertIn('--sans:"Inter"', text)


if __name__ == '__main__':
    unittest.main()
