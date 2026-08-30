# -*- coding: utf-8 -*-
"""把《漂亮朋友》源文件切成 25 章，输出 chapters_source.json（翻译的源数据）"""
import json
import re

SRC = "/Users/yuanyuankuaipao/Documents/翻译/漂亮朋友双语/漂亮朋友_utf8.txt"

# 章节标题：第X章（中文数字），标题行可能带尾随空格
HDR = re.compile(r'^第([一二三四五六七八九十百千零两0-9]+)章')

CN_DIGIT = {'零': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5,
            '六': 6, '七': 7, '八': 8, '九': 9}


def cn2int(s):
    """中文数字（1-99）转阿拉伯数字：二十五 -> 25"""
    s = s.strip()
    if s.isdigit():
        return int(s)
    if '十' in s:
        left, _, right = s.partition('十')
        tens = CN_DIGIT.get(left, 1)  # 十=10, 二十=20
        ones = CN_DIGIT.get(right, 0)
        return tens * 10 + ones
    n = 0
    for ch in s:
        n = n * 10 + CN_DIGIT[ch]
    return n


def main():
    s = open(SRC, encoding='utf-8').read()
    lines = s.split('\n')

    title = '漂亮朋友'
    author = '卡比丘'

    # 文案（"文案："标记之后，到第一个章节标题为止）
    blurb = []
    in_blurb = False
    for ln in lines:
        t = ln.strip()
        if HDR.match(t):
            break
        if t == '文案：':
            in_blurb = True
            continue
        if in_blurb and t:
            blurb.append(t)

    # 找章节标题行
    markers = []
    for i, ln in enumerate(lines):
        m = HDR.match(ln.strip())
        if m:
            markers.append((i, cn2int(m.group(1))))

    chapters = []
    for k, (start_idx, num) in enumerate(markers):
        end_idx = markers[k + 1][0] if k + 1 < len(markers) else len(lines)
        body = lines[start_idx + 1:end_idx]
        paras = []
        for ln in body:
            t = ln.strip()
            if not t:
                continue
            # 删非正文：作者有话说 / 上传声明 / 盗版站防屏蔽提示等
            if (t.startswith('作者有话说') or '用户上传' in t or t.startswith('声明：')
                    or '重要提示' in t or '书友' in t or '备用域名' in t or '老域名' in t):
                continue
            paras.append(t)
        chapters.append({'num': num, 'title': f'第 {num} 章', 'paras': paras})

    book = {
        'title': title,
        'title_en': 'Beautiful Friend',
        'author': author,
        'author_en': 'Ka Biqiu',
        'blurb': blurb,
        'chapters': chapters,
    }

    with open('chapters_source.json', 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, indent=1)

    total = sum(len(c['paras']) for c in chapters)
    print(f'共 {len(chapters)} 章，{total} 段；文案 {len(blurb)} 段')
    for c in chapters[:3]:
        print(f'  第{c["num"]}章: {len(c["paras"])} 段 | 首段: {c["paras"][0][:30]}')
    print('  ...')
    print(f'  第{chapters[-1]["num"]}章: {len(chapters[-1]["paras"])} 段 | 末段: {chapters[-1]["paras"][-1][:30]}')


if __name__ == '__main__':
    main()
