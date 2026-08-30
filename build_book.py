# -*- coding: utf-8 -*-
"""全本构建：合并 translations/chNN.json → book.json，并用 ECDICT 逐章挑词注释"""
import csv
import json
import os
import re

ECDICT = "/tmp/ECDICT-master/ecdict.csv"
LEMMA = "/tmp/ECDICT-master/lemma.en.txt"

LEVELS = {
    'zk':   {'label': '中考', 'color': '#7cb342'},
    'gk':   {'label': '高考', 'color': '#43a047'},
    'cet4': {'label': '四级', 'color': '#1e88e5'},
    'cet6': {'label': '六级', 'color': '#8e24aa'},
    'ky':   {'label': '考研', 'color': '#fb8c00'},
    'toefl': {'label': '托福', 'color': '#00acc1'},
    'ielts': {'label': '雅思', 'color': '#e53935'},
    'gre':  {'label': 'GRE', 'color': '#6d4c41'},
}
PRIORITY = ['zk', 'gk', 'cet4', 'cet6', 'ky', 'toefl', 'ielts', 'gre']
LEVEL_DIFF = {'zk': 1, 'gk': 2, 'cet4': 3, 'cet6': 4, 'ky': 5, 'toefl': 6, 'ielts': 7, 'gre': 8}

STOP = set("""a an the and or but if then else when while for of to in on at by with from
as is are was were be been being have has had do does did will would shall should can could
may might must not no nor so such this that these those it its he his she her they them
their we our you your i me my him us who whom whose which what where why how all any both
each few more most other some own same too very s t just about after before over under
again further once here there down up out off into toward towards upon within without""".split())

# 卷结构：起始章 → (卷名, 英文卷名)；本书无分卷
VOLUMES = []
VOLUME_TITLES = {zh for _, zh, _ in VOLUMES}


def volume_for(num):
    cur = None
    for start, zh, en in VOLUMES:
        if num >= start:
            cur = (zh, en)
    return cur or ('', '')


def strip_censor(zh):
    """去掉源文本中的审查斜杠（导/弹 → 导弹）"""
    return re.sub(r'(?<=[一-龥])/(?=[一-龥])', '', zh)


def load_ecdict():
    d = {}
    with open(ECDICT, encoding='utf-8', newline='') as f:
        r = csv.reader(f)
        next(r)
        for row in r:
            if len(row) < 10:
                continue
            w = row[0].strip().lower()
            if not w:
                continue
            d[w] = {
                'phonetic': row[1], 'translation': row[3], 'pos': row[4],
                'collins': row[5], 'tag': row[7], 'frq': row[9],
            }
    return d


def load_lemma():
    rev = {}
    with open(LEMMA, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith(';') or '->' not in line:
                continue
            left, right = line.split('->', 1)
            base = left.split('/')[0].strip().lower()
            if not base:
                continue
            for form in right.split(','):
                form = form.strip().lower()
                if form:
                    rev[form] = base
    return rev


def normalize_phonetic(p):
    if not p:
        return p
    p = p.strip().strip('/[]')
    for sep in ['; ', ', ', '. ']:
        if sep in p:
            p = p.split(sep)[0]
            break
    p = (p.replace('ә', 'ə').replace('є', 'ɛ').replace('ε', 'ɛ')
          .replace('ˊ', 'ˈ').replace('´', 'ˈ').replace("'", 'ˈ')
          .replace('.', 'ˌ').replace(':', 'ː').replace(' ', ''))
    return p


def clean_meaning(t):
    if not t:
        return ''
    first = t.split('\\n')[0]
    first = re.sub(r'\[[^\]]*\]', '', first)
    first = re.sub(r'\s+', ' ', first).strip()
    return first


def min_level(tag):
    for t in PRIORITY:
        if t in tag:
            return t
    return None


def is_hard(rec):
    tag = rec['tag'] or ''
    ml = min_level(tag)
    if ml and LEVEL_DIFF[ml] >= 3:
        return True
    if not ml:
        try:
            cs = int(rec['collins'] or 0)
        except (ValueError, TypeError):
            cs = 0
        try:
            f = int(rec['frq'] or 0)
        except (ValueError, TypeError):
            f = 0
        if cs == 0 and f == 0:
            return True
    return False


def score(rec):
    tag = rec['tag'] or ''
    ml = min_level(tag)
    s = 0
    if ml:
        s += LEVEL_DIFF[ml] * 30
    try:
        cs = int(rec['collins'] or 0)
    except (ValueError, TypeError):
        cs = 0
    s += (5 - cs) * 10
    try:
        f = int(rec['frq'] or 0)
    except (ValueError, TypeError):
        f = 0
    if f == 0:
        s += 30
    elif f >= 8000:
        s += 25
    elif f >= 4000:
        s += 15
    elif f >= 1500:
        s += 5
    return s


def proper_nouns():
    """从术语表提取专有名词，挑词时排除"""
    names = set()
    t = json.load(open('terminology.json', encoding='utf-8'))
    for cat in t.values():
        for v in cat.values():
            for tok in re.findall(r"[a-zA-Z']+", v):
                names.add(tok.lower())
    return names


def annotate_chapter(paras, ecdict, lemma, pn, seen):
    """为一章的 paras 挑词注释（seen 章内去重；words 按在英文中出现顺序排列，并记录表面词形）"""
    total = 0
    for para in paras:
        en = para['en']
        tokens = re.findall(r"[a-zA-Z']+", en)
        cands = {}   # base -> rec
        first = {}   # base -> 首次 token 下标
        forms = {}   # base -> [表面词形...]
        for idx, tok in enumerate(tokens):
            w = tok.strip("'").lower()
            if len(w) < 3:
                continue
            base = lemma.get(w) or w
            if base in STOP or base in pn or base in seen:
                continue
            rec = ecdict.get(base)
            if rec is None:
                rec = ecdict.get(w)
            if rec is None:
                continue
            tag = (rec['tag'] or '').strip()
            if not tag or not (rec['translation'] or ''):
                continue
            if base not in cands:
                cands[base] = rec
                first[base] = idx
                forms[base] = []
            forms[base].append(tok)
        hard = {w: rec for w, rec in cands.items() if is_hard(rec)}
        ranked = sorted(hard.items(), key=lambda kv: score(kv[1]), reverse=True)
        nwords = len(en.split())
        N = 3 if nwords < 30 else (4 if nwords < 70 else 5)
        # 先按难度取 top-N，再按在句中的首次出现顺序排序
        selected = sorted(ranked[:N], key=lambda kv: first[kv[0]])
        words = []
        for w, rec in selected:
            tag = (rec['tag'] or '').strip()
            tags = [t for t in PRIORITY if t in tag]
            main_level = tags[0] if tags else None
            color = LEVELS[main_level]['color'] if main_level else '#999999'
            words.append({
                'word': w, 'pos': '',
                'meaning': clean_meaning(rec['translation']),
                'phonetic': normalize_phonetic(rec['phonetic']),
                'tags': tags,
                'label': '·'.join(LEVELS[t]['label'] for t in tags),
                'color': color,
                'forms': forms[w],
            })
            seen.add(w)
            total += 1
        para['words'] = words
    return total


def main():
    print("加载 ECDICT...")
    ecdict = load_ecdict()
    print(f"  ECDICT 词条: {len(ecdict)}")
    lemma = load_lemma()
    print(f"  lemma 映射: {len(lemma)}")
    pn = proper_nouns()
    print(f"  专有名词排除: {len(pn)}")

    files = sorted(
        [f for f in os.listdir('translations') if re.fullmatch(r'ch\d+\.json', f)],
        key=lambda f: int(re.search(r'\d+', f).group())
    )

    book = {'title': '漂亮朋友', 'title_en': 'Beautiful Friend', 'author': 'Ka Biqiu', 'chapters': []}
    total_words = 0
    for f in files:
        ch = json.load(open(f'translations/{f}', encoding='utf-8'))
        num = ch['num']
        # 去卷标题段落 + 去审查斜杠 + 赋卷
        ch['paras'] = [p for p in ch['paras'] if p['zh'].strip() not in VOLUME_TITLES]
        for p in ch['paras']:
            p['zh'] = strip_censor(p['zh'])
        vol_zh, vol_en = volume_for(num)
        ch['volume'] = vol_zh
        ch['volume_en'] = vol_en
        n = annotate_chapter(ch['paras'], ecdict, lemma, pn, set())
        total_words += n
        book['chapters'].append(ch)
        print(f"  {f}: {len(ch['paras'])} 段, 卷《{vol_zh}》, 注释 {n} 词")

    with open('book.json', 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, indent=1)
    print(f"book.json 已生成：{len(book['chapters'])} 章，共 {total_words} 词条")


if __name__ == '__main__':
    main()
