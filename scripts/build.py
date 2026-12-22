#!/usr/bin/env python3
"""Builds Pinyin Iansui from Bpmf Iansui.

    python3 -m pip install -r requirements.txt
    python3 scripts/build.py                  # downloads the pinned source font
    python3 scripts/build.py --source FILE    # uses a copy you already have

Bpmf Iansui draws every Chinese character with its Zhuyin beside it. Each reading is composed of named parts, so this
script reads the Zhuyin off those parts, spells it in Hanyu Pinyin, draws the Pinyin in the font's own Latin letters
in a row above the character, and removes the Zhuyin. The readings, their order and their variation selectors stay
exactly as in the source font: no selector is the 1st reading, U+E01E1 the 2nd, U+E01E2 the 3rd, and so on.

Writes
    fonts/ttf/PinyinIansui-Regular.ttf          to install on a computer
    fonts/webfonts/PinyinIansui-Regular.woff2   the same font for web pages
"""
import argparse
import hashlib
import io
import os
import re
import sys
import unicodedata
import urllib.request

from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphComponent

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
SOURCE_COMMIT = 'fa20c2bb5e2986856974f00c93a662d0805c92a0'
SOURCE_URL = f'https://raw.githubusercontent.com/ButTaiwan/bpmfvs/{SOURCE_COMMIT}/fonts/BpmfIansui-Regular.ttf'
SOURCE_SHA256 = '25643a960a422e63de27a62c8ad31840c8c3bda457b2c2303494a3250b45ec57'

VERSION = '1.100'
FAMILY, FAMILY_ZH = 'Pinyin Iansui', '拼音芫荽'
PROJECT_URL = 'https://github.com/wonderix-edtech/pinyin-iansui'
LICENSE = ('This Font Software is licensed under the SIL Open Font License, Version 1.1. '
           'This license is available with a FAQ at: https://openfontlicense.org')
LICENSE_URL = 'https://openfontlicense.org'

# Layout, in font units (1 em = 1000).
CELL = 1300     # advance of a character with a reading
SIZE = 0.46     # size of the Pinyin letters, relative to the font's own Latin letters
MARGIN = 50     # least room at each side of a cell; a longer syllable (zhuāng) is drawn narrower
HAN_TOP = 870   # the Pinyin's lowest point (the tail of a g) stays above this
PAD = 20        # room above the highest tone mark
TALLER = 500    # in vertical text, how much taller a character with a reading is than the source's 1000

# Zhuyin part names in the source font, and how they are spelled.
INITIALS = ('b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 'g', 'k', 'h', 'j', 'q', 'x', 'zh', 'ch', 'sh', 'r', 'z', 'c', 's')
SYLLABIC = ('zh', 'ch', 'sh', 'r', 'z', 'c', 's')
MEDIALS = ('i', 'u', 'iu')
TONES = {'tone2': 2, 'tone3': 3, 'tone4': 4, 'tone5': 0}  # no part: 1st tone; tone5: neutral, written with no mark
MARKS = {1: '\u0304', 2: '\u0301', 3: '\u030c', 4: '\u0300'}
ALONE = {'eh': 'ê'}  # every other final is spelled like its part name
WITH_I = {None: 'i', 'a': 'ia', 'o': 'io', 'eh': 'ie', 'ai': 'iai', 'ao': 'iao', 'ou': 'iu', 'an': 'ian', 'en': 'in',
          'ang': 'iang', 'eng': 'ing'}
ZERO_I = {None: 'yi', 'a': 'ya', 'o': 'yo', 'eh': 'ye', 'ai': 'yai', 'ao': 'yao', 'ou': 'you', 'an': 'yan',
          'en': 'yin', 'ang': 'yang', 'eng': 'ying'}
WITH_U = {None: 'u', 'a': 'ua', 'o': 'uo', 'ai': 'uai', 'ei': 'ui', 'an': 'uan', 'en': 'un', 'ang': 'uang',
          'eng': 'ong'}
ZERO_U = {None: 'wu', 'a': 'wa', 'o': 'wo', 'ai': 'wai', 'ei': 'wei', 'an': 'wan', 'en': 'wen', 'ang': 'wang',
          'eng': 'weng'}
WITH_V = {None: 'ü', 'eh': 'üe', 'an': 'üan', 'en': 'ün', 'eng': 'iong'}
ZERO_V = {None: 'yu', 'eh': 'yue', 'an': 'yuan', 'en': 'yun', 'eng': 'yong'}


def is_zhuyin(name):
    return name.startswith(('zy', 'tone'))


def pinyin(parts):
    """The Pinyin of one reading, from its parts in order: ['zych', 'zyang', 'tone2'] is 'cháng'."""
    initial = medial = final = None
    tone = 1
    for part in parts:
        if part in TONES:
            tone = TONES[part]
            continue
        sound = part[2:]
        if initial is medial is final is None and sound in INITIALS:
            initial = sound
        elif medial is final is None and sound in MEDIALS:
            medial = sound
        elif final is None:
            final = sound
        else:
            raise ValueError(f'not one syllable: {parts}')
    if medial is None and final is None:
        if initial not in SYLLABIC:
            raise ValueError(f'no vowel: {parts}')
        rime = 'i'  # zhi, chi, shi, ri, zi, ci, si
    elif medial is None:
        rime = ALONE.get(final, final)
    elif medial == 'i':
        rime = (WITH_I if initial else ZERO_I)[final]
    elif medial == 'u':
        rime = (WITH_U if initial else ZERO_U)[final]
    else:
        rime = (WITH_V if initial else ZERO_V)[final]
        if initial in ('j', 'q', 'x'):
            rime = rime.replace('ü', 'u')  # the two dots stay only after n and l
    syllable = (initial or '') + rime
    if tone == 0:
        return syllable
    # The mark goes on a, else e, else the o of ou, else the last vowel.
    at = next((syllable.index(v) for v in ('a', 'e', 'ê', 'ou') if v in syllable), None)
    if at is None:
        at = max(i for i, ch in enumerate(syllable) if ch in 'iouü')
    return unicodedata.normalize('NFC', syllable[:at + 1] + MARKS[tone] + syllable[at + 1:])


def glyph_name(syllable):
    """An ASCII glyph name for a syllable: py_he2, py_lv4, py_eh4 (ê), py_zhe (neutral tone)."""
    base = unicodedata.normalize('NFD', syllable)
    tone = next((t for t, mark in MARKS.items() if mark in base), 0)
    letters = unicodedata.normalize('NFC', ''.join(ch for ch in base if ch not in MARKS.values()))
    return 'py_' + letters.replace('ü', 'v').replace('ê', 'eh') + (str(tone) if tone else '')


def draw_syllable(font, syllable, baseline):
    """The outline of a syllable, centred in a cell."""
    cmap, glyphs, hmtx = font.getBestCmap(), font.getGlyphSet(), font['hmtx']
    letters = []
    for ch in syllable:
        if ord(ch) in cmap:
            letters.append([(cmap[ord(ch)], 0, 0, 1)])
            continue
        # The source font has no ê: put a small ^ and then the tone's combining mark over an e.
        base, *marks = unicodedata.normalize('NFD', ch)
        if base != 'e' or not marks or marks[0] != '\u0302':
            sys.exit(f'the source font cannot draw {ch!r} of {syllable}')
        parts = [(cmap[ord('e')], 0, 0, 1), (cmap[ord('^')], 60, 270, 0.75)]
        parts += [(cmap[ord(mark)], 486, 220, 1) for mark in marks[1:]]
        letters.append(parts)
    natural = sum(hmtx[parts[0][0]][0] for parts in letters) * SIZE
    squeeze = min(1.0, (CELL - 2 * MARGIN) / natural)
    sx = SIZE * squeeze
    x = (CELL - natural * squeeze) / 2
    pen = TTGlyphPen(glyphs)
    for parts in letters:
        for name, dx, dy, k in parts:
            glyphs[name].draw(TransformPen(pen, (sx * k, 0, 0, SIZE * k, x + dx * sx, baseline + dy * SIZE)))
        x += hmtx[parts[0][0]][0] * sx
    return pen.glyph()


def component(name):
    part = GlyphComponent()
    part.glyphName, part.x, part.y, part.flags = name, 0, 0, 0
    return part


def add_pinyin(font):
    """Replaces the Zhuyin of every character with Pinyin. Returns the syllables drawn."""
    glyf, hmtx, vmtx, cmap = font['glyf'], font['hmtx'], font['vmtx'], font.getBestCmap()
    cells = [name for name in font.getGlyphOrder() if hmtx[name][0] == 1500]  # every full width glyph of the source

    glyphs = font.getGlyphSet()
    low = high = 0
    for ch in 'abcdefghijklmnopqrstuwxyzüāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ':
        pen = BoundsPen(glyphs)
        glyphs[cmap[ord(ch)]].draw(pen)
        low, high = min(low, pen.bounds[1]), max(high, pen.bounds[3])
    baseline = HAN_TOP - round(low * SIZE)
    ascent = baseline + round(high * SIZE) + PAD

    syllables, read = {}, []
    for name in cells:
        glyph = glyf[name]
        # Vertical text: where the top of the glyph's cell is.
        cell_top = vmtx[name][1] + getattr(glyph, 'yMax', 0)
        parts = [c.glyphName for c in glyph.components if is_zhuyin(c.glyphName)] if glyph.isComposite() else []
        if not parts:
            hmtx[name] = (1000, hmtx[name][1])  # punctuation and bare characters: 1 em, nothing above
            continue
        syllable = pinyin(parts)
        syllables[glyph_name(syllable)] = syllable
        glyph.components = [c for c in glyph.components if not is_zhuyin(c.glyphName)]
        for part in glyph.components:
            part.x += (CELL - 1000) // 2  # the source draws the character in the first 1000 units
        glyph.components.append(component(glyph_name(syllable)))
        read.append((name, cell_top))

    for name, syllable in sorted(syllables.items()):
        glyf[name] = draw_syllable(font, syllable, baseline)
        glyf[name].recalcBounds(glyf)
        hmtx[name] = (0, glyf[name].xMin)  # only ever drawn as a part of a character
        vmtx[name] = (0, 0)
    for name, cell_top in read:
        glyf[name].recalcBounds(glyf)
        hmtx[name] = (CELL, glyf[name].xMin)
        # The cell grows upwards by the row of Pinyin, so the Pinyin clears the character before it.
        vmtx[name] = (1000 + TALLER, cell_top + TALLER - glyf[name].yMax)

    font['hhea'].ascent = font['OS/2'].sTypoAscender = ascent
    font['OS/2'].usWinAscent = max(font['OS/2'].usWinAscent, ascent)
    return syllables


def drop_unused(font):
    """Leaves out the source's Zhuyin parts and the private use code points that type them."""
    options = subset.Options()
    options.layout_features = ['*']
    options.name_IDs = ['*']
    options.name_languages = ['*']
    options.notdef_outline = True
    options.glyph_names = True  # py_he2 and the like, so anyone can see what each part says
    options.recalc_timestamp = False
    subsetter = subset.Subsetter(options)
    selectors = {s for t in font['cmap'].tables if t.format == 14 for s in t.uvsDict}
    subsetter.populate(unicodes={u for u in font.getBestCmap() if not 0xE000 <= u <= 0xF8FF} | selectors)
    subsetter.subset(font)


def copyright_lines():
    """The copyright lines at the top of OFL.txt, so the font and the license file always say the same."""
    with open(os.path.join(ROOT, 'OFL.txt'), encoding='utf-8') as f:
        return [line.strip() for line in f if re.match(r'Copyright \d{4} ', line)]


def set_names(font):
    table = font['name']
    table.names = []
    english = {0: ' '.join(copyright_lines()), 1: FAMILY, 2: 'Regular', 3: f'{VERSION};PinyinIansui-Regular',
               4: f'{FAMILY} Regular', 5: f'Version {VERSION}', 6: 'PinyinIansui-Regular', 11: PROJECT_URL,
               13: LICENSE, 14: LICENSE_URL}
    for name_id, text in english.items():
        table.setName(text, name_id, 3, 1, 0x409)
    for name_id, text in {1: FAMILY_ZH, 2: 'Regular', 4: f'{FAMILY_ZH} Regular'}.items():
        table.setName(text, name_id, 3, 1, 0x404)
    font['head'].fontRevision = float(VERSION)
    font['OS/2'].version = 4  # the source sets a version 4 flag (use typographic metrics) in a version 3 table
    font['OS/2'].achVendID = 'NONE'  # the source's vendor ID belongs to its author


def main():
    parser = argparse.ArgumentParser(description='Builds Pinyin Iansui from Bpmf Iansui.')
    parser.add_argument('--source', help='BpmfIansui-Regular.ttf already on disk (default: download the pinned one)')
    parser.add_argument('--out', default=os.path.join(ROOT, 'fonts'))
    args = parser.parse_args()
    if args.source:
        with open(args.source, 'rb') as f:
            data = f.read()
    else:
        with urllib.request.urlopen(SOURCE_URL) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        sys.exit('the source font is not the pinned version')

    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    syllables = add_pinyin(font)
    set_names(font)
    drop_unused(font)
    for folder, extension, flavor in (('ttf', 'ttf', None), ('webfonts', 'woff2', 'woff2')):
        path = os.path.join(args.out, folder, f'PinyinIansui-Regular.{extension}')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        font.flavor = flavor
        font.save(path)
        print(f'{os.path.relpath(path, ROOT)}: {os.path.getsize(path)} bytes')
    print(f'{len(syllables)} syllables, ascent {font["hhea"].ascent}')


if __name__ == '__main__':
    main()
