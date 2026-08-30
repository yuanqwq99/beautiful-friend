# -*- coding: utf-8 -*-
"""从 book.json 手工打包全本 EPUB3（多章 + 目录）"""
import json
import re
import zipfile
import datetime


def esc(s):
    return (s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def en_colored(para):
    """英文段中给已注释词标上其等级颜色"""
    cmap = {}
    for w in para.get('words') or []:
        color = w.get('color') or '#1a1a1a'
        for f in w.get('forms') or [w['word']]:
            cmap[f.lower()] = color
    out = []
    last = 0
    for m in re.finditer(r"[a-zA-Z']+", para['en']):
        out.append(esc(para['en'][last:m.start()]))
        tok = m.group()
        color = cmap.get(tok.lower())
        out.append(f'<span style="color:{color};">{esc(tok)}</span>' if color else esc(tok))
        last = m.end()
    out.append(esc(para['en'][last:]))
    return ''.join(out)


CSS = """
body { font-family: "Songti SC", "Noto Serif CJK SC", serif; line-height: 1.7; color: #1a1a1a; }
h1 { text-align: center; font-size: 1.6em; margin: 1em 0 0.2em; }
p.subtitle { text-align: center; color: #777; font-size: 0.9em; margin: 0 0 0.6em; }
h2.vol { text-align: center; font-size: 1.1em; color: #444; margin: 0.5em 0 0.2em; }
h2.ch { text-align: center; font-size: 1.1em; color: #444; margin: 0 0 1em; }
p.en { font-family: Georgia, "Times New Roman", serif; color: #1a1a1a; margin: 0.7em 0 0.1em; }
p.zh { color: #1a1a1a; font-size: 0.9em; margin: 0 0 0.15em; }
p.gloss { font-size: 0.78em; color: #1a1a1a; margin: 0.15em 0 0.9em; padding-left: 0.5em; border-left: 2px solid #e0e0e0; }
p.gloss .ph { font-family: Georgia, "Times New Roman", serif; }
"""


def build_chapter_body(ch):
    parts = [f'<h2 class="ch">{esc(ch["chapter"])} · {esc(ch["chapter_en"])}</h2>']
    for p in ch['paras']:
        parts.append(f'<p class="en">{en_colored(p)}</p>')
        parts.append(f'<p class="zh">{esc(p["zh"])}</p>')
        if p.get('words'):
            gloss = []
            for w in p['words']:
                color = w.get('color') or '#1a1a1a'
                ph = f'<span class="ph">/{esc(w["phonetic"])}/</span>' if w.get('phonetic') else ''
                gloss.append(
                    f'<span style="color:{color};">'
                    f'<b>{esc(w["word"])}</b>&#160; {ph}&#160; {esc(w["meaning"])}'
                    f'</span>'
                )
            parts.append('<p class="gloss">' + '<br/>'.join(gloss) + '</p>')
    return '\n'.join(parts)


def build_xhtml(title, body):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="zh-CN" xml:lang="zh-CN">
<head><meta charset="utf-8"/><title>{esc(title)}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>{body}</body>
</html>"""


def main():
    book = json.load(open('book.json', encoding='utf-8'))
    chapters = book['chapters']
    title = f'{book["title"]} {book["title_en"]}'

    # 正文：每章一个 xhtml
    ch_files = []
    for i, ch in enumerate(chapters, 1):
        body = build_chapter_body(ch)
        xhtml = build_xhtml(f'{ch["chapter"]} {ch["chapter_en"]}', body)
        fn = f'chapter{i}.xhtml'
        ch_files.append((fn, f'{ch["chapter"]} {ch["chapter_en"]}'))
        with open('/tmp/_epub_' + fn, 'w', encoding='utf-8') as f:
            f.write(xhtml)

    # 目录
    toc_items = '\n'.join(
        f'<li><a href="{fn}">{esc(label)}</a></li>' for fn, label in ch_files)
    nav = build_xhtml('目录', f'<nav epub:type="toc" id="toc"><h1>目录</h1><ol>{toc_items}</ol></nav>')

    now = datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')
    manifest_items = '\n'.join(
        f'<item id="ch{i}" href="{fn}" media-type="application/xhtml+xml"/>'
        for i, (fn, _) in enumerate(ch_files, 1))
    spine_items = '\n'.join(f'<itemref idref="ch{i}"/>' for i in range(1, len(ch_files) + 1))
    opf = f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="zh-CN">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">piao-liang-peng-you</dc:identifier>
    <dc:title>{esc(title)}</dc:title>
    <dc:creator>{esc(book["author"])}</dc:creator>
    <dc:language>zh-CN</dc:language>
    <meta property="dcterms:modified">{now}</meta>
  </metadata>
  <manifest>
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="css" href="style.css" media-type="text/css"/>
    {manifest_items}
  </manifest>
  <spine>{spine_items}</spine>
</package>"""

    container = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>"""

    out = '漂亮朋友_全本.epub'
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', container)
        z.writestr('content.opf', opf)
        z.writestr('nav.xhtml', nav)
        z.writestr('style.css', CSS)
        for fn, _ in ch_files:
            z.write('/tmp/_epub_' + fn, fn)
    print(f'EPUB 已生成：{out}（{len(ch_files)} 章）')


if __name__ == '__main__':
    main()
