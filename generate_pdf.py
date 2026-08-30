# -*- coding: utf-8 -*-
"""从 book.json 生成全本中英对照 PDF（含分级分色词汇注释）"""
import json
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

F = "/System/Library/Fonts/Supplemental/"
pdfmetrics.registerFont(TTFont('Songti', F + 'Songti.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('Songti-Light', F + 'Songti.ttc', subfontIndex=3))
pdfmetrics.registerFont(TTFont('TimesNR', F + 'Times New Roman.ttf'))
pdfmetrics.registerFont(TTFont('TimesNR-Bold', F + 'Times New Roman Bold.ttf'))
pdfmetrics.registerFont(TTFont('STIX2', F + 'STIXTwoText.ttf'))
registerFontFamily('TimesNR', normal='TimesNR', bold='TimesNR-Bold')

INK = '#2b2b2b'
MUTED = '#8a8a8a'


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def gloss_line(words):
    parts = []
    for w in words:
        color = w.get('color') or '#1a1a1a'
        word = f'<b>{esc(w["word"])}</b>'
        ph = ''
        if w.get('phonetic'):
            ph = f'<font face="STIX2">/{esc(w["phonetic"])}/</font>'
        meaning = f'{esc(w["meaning"])}'
        parts.append(f'<font color="{color}">{word}&nbsp; {ph}&nbsp; {meaning}</font>')
    return '<br/>'.join(parts)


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
        out.append(f'<font color="{color}">{esc(tok)}</font>' if color else esc(tok))
        last = m.end()
    out.append(esc(para['en'][last:]))
    return ''.join(out)


def main():
    book = json.load(open('book.json', encoding='utf-8'))

    doc = SimpleDocTemplate(
        '漂亮朋友_全本_中英对照.pdf', pagesize=A4,
        leftMargin=2.2 * cm, rightMargin=2.2 * cm,
        topMargin=2.0 * cm, bottomMargin=2.0 * cm,
        title=f'{book["title"]} 中英对照（全本）',
        author=book['author'],
    )

    st_title = ParagraphStyle('t', fontName='Songti', fontSize=22, leading=30,
                              alignment=TA_CENTER, textColor=INK, spaceAfter=4)
    st_sub = ParagraphStyle('s', fontName='TimesNR', fontSize=13, leading=18,
                            alignment=TA_CENTER, textColor=MUTED, spaceAfter=2)
    st_vol = ParagraphStyle('v', fontName='Songti', fontSize=13, leading=18,
                            alignment=TA_CENTER, textColor='#555555', spaceBefore=10, spaceAfter=2)
    st_chapter = ParagraphStyle('c', fontName='Songti', fontSize=16, leading=22,
                                alignment=TA_CENTER, textColor=INK, spaceBefore=6, spaceAfter=2)
    st_chapter_en = ParagraphStyle('ce', fontName='TimesNR', fontSize=12, leading=17,
                                   alignment=TA_CENTER, textColor=MUTED, spaceAfter=10)
    st_en = ParagraphStyle('en', fontName='TimesNR', fontSize=13, leading=19.5,
                           alignment=TA_LEFT, textColor='#1a1a1a', spaceBefore=7, spaceAfter=2)
    st_zh = ParagraphStyle('zh', fontName='Songti-Light', fontSize=11, leading=16,
                           alignment=TA_LEFT, textColor='#1a1a1a', spaceAfter=3)
    st_gloss = ParagraphStyle('gl', fontName='Songti-Light', fontSize=10, leading=15,
                              alignment=TA_LEFT, textColor='#1a1a1a', spaceAfter=6)

    story = []
    story.append(Paragraph(esc(book['title']), st_title))
    story.append(Paragraph(f'{esc(book["title_en"])} · by {esc(book["author"])}', st_sub))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width='100%', thickness=0.7, color='#d9d9d9'))

    last_vol = None
    for ch in book['chapters']:
        if ch.get('volume') and ch['volume'] != last_vol:
            last_vol = ch['volume']
            story.append(Spacer(1, 24))
            story.append(Paragraph(
                f'{esc(ch["volume"])} <font face="TimesNR">{esc(ch["volume_en"])}</font>', st_vol))
            story.append(HRFlowable(width='40%', thickness=0.5, color='#d9d9d9'))
            story.append(Spacer(1, 8))
        else:
            story.append(Spacer(1, 16))
        story.append(Paragraph(esc(ch['chapter']), st_chapter))
        story.append(Paragraph(esc(ch['chapter_en']), st_chapter_en))

        for para in ch['paras']:
            story.append(Paragraph(en_colored(para), st_en))
            story.append(Paragraph(esc(para['zh']), st_zh))
            if para.get('words'):
                story.append(Paragraph(gloss_line(para['words']), st_gloss))

    doc.build(story)
    print(f"PDF 已生成：漂亮朋友_全本_中英对照.pdf（{len(book['chapters'])} 章）")


if __name__ == '__main__':
    main()
