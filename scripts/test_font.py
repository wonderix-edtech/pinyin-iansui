#!/usr/bin/env python3
"""Checks the built fonts against the source font.

    python3 scripts/test_font.py                  # downloads the pinned source font
    SOURCE_FONT=FILE python3 scripts/test_font.py   # uses a copy you already have
"""
import io
import os
import unittest
import urllib.request

from fontTools.ttLib import TTFont

import build

TTF = os.path.join(build.ROOT, 'fonts/ttf/PinyinIansui-Regular.ttf')
WOFF2 = os.path.join(build.ROOT, 'fonts/webfonts/PinyinIansui-Regular.woff2')
FIRST_SELECTOR = 0xE01E0  # the bare character; U+E01E1 is the 2nd reading


def load_source():
    path = os.environ.get('SOURCE_FONT')
    if path:
        return TTFont(path)
    with urllib.request.urlopen(build.SOURCE_URL) as response:
        return TTFont(io.BytesIO(response.read()))


def glyphs_by_code(font):
    """{(character code, selector or None): glyph name} for everything the font can draw."""
    cmap = font.getBestCmap()
    table = {(code, None): name for code, name in cmap.items() if not 0xE000 <= code <= 0xF8FF}
    for selector, pairs in next(t for t in font['cmap'].tables if t.format == 14).uvsDict.items():
        for code, name in pairs:
            table[code, selector] = name or cmap[code]
    return table


def parts_of(font, name):
    glyph = font['glyf'][name]
    return [c.glyphName for c in glyph.components] if glyph.isComposite() else []


class Spelling(unittest.TestCase):
    def test_rules(self):
        cases = {
            'h e tone2': 'hé', 'ch ang tone2': 'cháng', 'zh ang tone3': 'zhǎng', 'zh u ang': 'zhuāng', 'zh e tone5': 'zhe',
            'sh tone2': 'shí', 's': 'sī', 'r tone4': 'rì', 'n iu tone3': 'nǚ', 'l iu tone4': 'lǜ', 'l iu eh tone4': 'lüè',
            'j iu': 'jū', 'q iu eh tone4': 'què', 'x iu an tone2': 'xuán', 'iu tone2': 'yú', 'iu eng tone3': 'yǒng',
            'j iu eng tone3': 'jiǒng', 'i': 'yī', 'i ou tone3': 'yǒu', 'd i ou': 'diū', 'u tone3': 'wǔ', 'u eng': 'wēng',
            'h u eng tone2': 'hóng', 'g u ei tone4': 'guì', 'd u en': 'dūn', 'b o tone2': 'bó', 'er tone2': 'ér',
            'x i eng tone2': 'xíng', 'i en': 'yīn', 'eh tone4': 'ề', 'h ou tone4': 'hòu', 'h ao tone3': 'hǎo',
        }
        for sounds, expected in cases.items():
            parts = [s if s.startswith('tone') else 'zy' + s for s in sounds.split()]
            self.assertEqual(build.pinyin(parts), expected, sounds)


class Font(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source, cls.font = load_source(), TTFont(TTF)
        cls.before, cls.after = glyphs_by_code(cls.source), glyphs_by_code(cls.font)

    def test_same_characters_and_selectors(self):
        self.assertEqual(set(self.before), set(self.after))

    def test_every_reading_is_the_source_reading(self):
        checked = 0
        for key, name in self.before.items():
            zhuyin = [p for p in parts_of(self.source, name) if build.is_zhuyin(p)]
            drawn = [p for p in parts_of(self.font, self.after[key]) if p.startswith('py_')]
            expected = [build.glyph_name(build.pinyin(zhuyin))] if zhuyin else []
            self.assertEqual(drawn, expected, f'{chr(key[0])} {key[1]}')
            checked += bool(zhuyin)
        self.assertGreater(checked, 9000)

    def test_characters_are_drawn_as_in_the_source(self):
        def outline(font, name):
            glyph = font['glyf'][name]
            return list(glyph.getCoordinates(font['glyf'])[0]) if glyph.numberOfContours > 0 else []
        for key, name in self.before.items():
            han = [p for p in parts_of(self.source, name) if not build.is_zhuyin(p)]
            kept = [p for p in parts_of(self.font, self.after[key]) if not p.startswith('py_')]
            self.assertEqual([outline(self.source, p) for p in han], [outline(self.font, p) for p in kept], chr(key[0]))

    def test_layout(self):
        hmtx, glyf, ascent = self.font['hmtx'], self.font['glyf'], self.font['hhea'].ascent
        self.assertEqual(hmtx[self.after[ord('和'), None]][0], build.CELL)
        self.assertEqual(hmtx[self.after[ord('，'), None]][0], 1000)
        self.assertEqual(self.font['OS/2'].sTypoAscender, ascent)
        for name in self.font.getGlyphOrder():
            if name.startswith('py_'):
                glyph = glyf[name]
                self.assertGreater(glyph.numberOfContours, 0, name)
                self.assertGreaterEqual(glyph.yMin, build.HAN_TOP - 1, name)
                self.assertLessEqual(glyph.yMax, ascent, name)
                self.assertGreaterEqual(glyph.xMin, 0, name)
                self.assertLessEqual(glyph.xMax, build.CELL, name)

    def test_vertical_layout(self):
        """In vertical text the Pinyin stays inside its own cell, and the character stays where the source puts it."""
        def cell(font, name):
            """The top and the bottom of the cell, measured from the glyph's own baseline."""
            height, bearing = font['vmtx'][name]
            top = bearing + getattr(font['glyf'][name], 'yMax', 0)
            return top, top - height
        for key, name in self.after.items():
            source_top, source_bottom = cell(self.source, self.before[key])
            top, bottom = cell(self.font, name)
            self.assertEqual(bottom, source_bottom, chr(key[0]))
            if any(p.startswith('py_') for p in parts_of(self.font, name)):
                self.assertEqual(top, source_top + build.TALLER, chr(key[0]))
                self.assertGreaterEqual(top, self.font['glyf'][name].yMax, chr(key[0]))
            else:
                self.assertEqual(top, source_top, chr(key[0]))

    def test_no_zhuyin_parts_left(self):
        self.assertFalse([n for n in self.font.getGlyphOrder() if build.is_zhuyin(n) or n.startswith('z_')])
        self.assertFalse([u for u in self.font.getBestCmap() if 0xE000 <= u <= 0xF8FF])

    def test_names_and_license(self):
        names = self.font['name']
        lines = build.copyright_lines()
        self.assertEqual([line.split('The ')[1].split(' Project')[0] for line in lines],
                         ['Klee', 'Iansui', 'Bpmf', 'Pinyin Iansui'])
        self.assertEqual(names.getDebugName(0), ' '.join(lines))
        self.assertEqual(names.getDebugName(1), build.FAMILY)
        self.assertIn('SIL Open Font License, Version 1.1', names.getDebugName(13))
        self.assertEqual(self.font['OS/2'].fsType, 0)  # free to install and embed

    def test_web_font_is_the_same_font(self):
        web = TTFont(WOFF2)
        self.assertEqual(glyphs_by_code(web), self.after)
        self.assertEqual(web['hmtx'].metrics, self.font['hmtx'].metrics)
        self.assertEqual(web['vmtx'].metrics, self.font['vmtx'].metrics)
        self.assertEqual(web['name'].getDebugName(0), self.font['name'].getDebugName(0))


if __name__ == '__main__':
    unittest.main(verbosity=2)
