# -*- coding: utf-8 -*-
"""从 ECDICT 提取全书所有单词词条 → dict.js（前端点击查词用）"""
import json
import re

from build_book import (
    load_ecdict, load_lemma, normalize_phonetic, clean_meaning, LEVELS, PRIORITY,
)


def main():
    print("加载 ECDICT...")
    ecdict = load_ecdict()
    print("加载 lemma...")
    lemma = load_lemma()

    book = json.load(open('book.json', encoding='utf-8'))

    tokens = set()
    for ch in book['chapters']:
        for p in ch['paras']:
            for t in re.findall(r"[a-zA-Z']+", p['en']):
                w = t.strip("'").lower()
                if w:
                    tokens.add(w)

    DICT = {}
    for w in tokens:
        rec = ecdict.get(w)
        if rec is None:
            base = lemma.get(w)
            if base and base != w:
                rec = ecdict.get(base)
        if rec is None:
            continue
        meaning = clean_meaning(rec['translation'])
        if not meaning:
            continue
        tag = (rec['tag'] or '').strip()
        tags = [t for t in PRIORITY if t in tag]
        main_level = tags[0] if tags else None
        DICT[w] = {
            'phonetic': normalize_phonetic(rec['phonetic']),
            'meaning': meaning,
            'label': '·'.join(LEVELS[t]['label'] for t in tags),
            'color': LEVELS[main_level]['color'] if main_level else '#999999',
        }

    with open('dict.js', 'w', encoding='utf-8') as f:
        f.write('window.DICT = ' + json.dumps(DICT, ensure_ascii=False) + ';\n')
    print(f'dict.js 生成：{len(DICT)} 词条（全书共 {len(tokens)} 个词形）')


if __name__ == '__main__':
    main()
