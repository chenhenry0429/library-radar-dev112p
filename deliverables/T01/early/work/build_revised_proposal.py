from pathlib import Path
import html
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Flowable, Frame, KeepTogether, PageBreak,
    PageTemplate, Paragraph, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs' / 'DEV112P_图书馆多座位检测_项目提案_修订稿.md'
TARGET = SOURCE.with_suffix('.pdf')

pdfmetrics.registerFont(TTFont('CJK', r'C:\Windows\Fonts\msyh.ttc', subfontIndex=0))
pdfmetrics.registerFont(TTFont('CJK-Bold', r'C:\Windows\Fonts\msyhbd.ttc', subfontIndex=0))
pdfmetrics.registerFontFamily('CJK', normal='CJK', bold='CJK-Bold', italic='CJK', boldItalic='CJK-Bold')

INK = colors.HexColor('#19323A')
TEAL = colors.HexColor('#136C75')
MUTED = colors.HexColor('#54676D')
PALE = colors.HexColor('#EEF5F5')
LINE = colors.HexColor('#C9D9DB')
PAGE_W, PAGE_H = A4
MARGIN = 46
CONTENT_W = PAGE_W - 2 * MARGIN

STYLES = {
    'title': ParagraphStyle('TitleCN', fontName='CJK-Bold', fontSize=21, leading=31,
                            textColor=INK, spaceAfter=12, wordWrap='CJK'),
    'h2': ParagraphStyle('HeadingCN', fontName='CJK-Bold', fontSize=14.5, leading=22,
                         textColor=TEAL, spaceBefore=8, spaceAfter=9, keepWithNext=True, wordWrap='CJK'),
    'h3': ParagraphStyle('SubheadingCN', fontName='CJK-Bold', fontSize=11, leading=18,
                         textColor=INK, spaceBefore=8, spaceAfter=5, keepWithNext=True, wordWrap='CJK'),
    'body': ParagraphStyle('BodyCN', fontName='CJK', fontSize=9.65, leading=16,
                           textColor=INK, spaceAfter=7, wordWrap='CJK', splitLongWords=True),
    'table': ParagraphStyle('TableCN', fontName='CJK', fontSize=8.6, leading=13.4,
                            textColor=INK, wordWrap='CJK', spaceAfter=0),
    'thead': ParagraphStyle('TableHeadCN', fontName='CJK-Bold', fontSize=8.7, leading=13.5,
                            textColor=colors.white, wordWrap='CJK'),
    'caption': ParagraphStyle('CaptionCN', fontName='CJK', fontSize=8.4, leading=13,
                              textColor=MUTED, spaceAfter=8, wordWrap='CJK'),
    'reference': ParagraphStyle('ReferenceCN', fontName='CJK', fontSize=8.1, leading=12.7,
                                textColor=MUTED, spaceAfter=6, wordWrap='CJK', splitLongWords=True),
}


def markup(text):
    text = html.escape(text)
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'(https://[^\s]+)', r'<link href="\1" color="#136C75">\1</link>', text)
    return text


class SeatingDiagram(Flowable):
    def __init__(self):
        super().__init__()
        self.width = CONTENT_W
        self.height = 178

    def draw(self):
        c = self.canv
        x0, w, center_y, lane_h = 54, CONTENT_W - 108, 84, 61
        cell_w = w / 3
        c.setFillColor(PALE)
        c.roundRect(0, 0, CONTENT_W, 172, 7, fill=1, stroke=0)
        c.setFont('CJK-Bold', 9)
        c.setFillColor(TEAL)
        c.drawString(13, 156, 'T01 六人桌：独立高隔间的候选布点')
        c.setLineWidth(3)
        c.setStrokeColor(MUTED)
        c.line(x0, center_y, x0 + w, center_y)
        c.setLineWidth(1.6)
        for i in range(4):
            x = x0 + i * cell_w
            c.line(x, center_y - lane_h, x, center_y + lane_h)
        c.setFont('CJK', 7.2)
        c.setFillColor(MUTED)
        c.drawString(8, center_y + 3, '中间隔板')
        for row, sign in [('A', 1), ('B', -1)]:
            for i in range(3):
                cx = x0 + (i + 0.5) * cell_w
                seat_y = center_y + sign * 43
                node_y = center_y + sign * 11
                c.setFillColor(colors.white)
                c.setStrokeColor(LINE)
                c.roundRect(cx - 24, seat_y - 10, 48, 20, 4, stroke=1, fill=1)
                c.setFillColor(INK)
                c.setFont('CJK-Bold', 8.8)
                c.drawCentredString(cx, seat_y - 3, f'{row}{i + 1}')
                c.setFillColor(TEAL)
                c.circle(cx, node_y, 4, fill=1, stroke=0)
                c.setFont('CJK', 6.5)
                c.drawString(cx + 6, node_y - 2, 'R')
                end_y = seat_y - sign * 14
                c.setStrokeColor(TEAL)
                c.setLineWidth(1)
                c.line(cx, node_y + sign * 5, cx, end_y)
                p = c.beginPath()
                p.moveTo(cx, end_y)
                p.lineTo(cx - 3, end_y - sign * 5)
                p.lineTo(cx + 3, end_y - sign * 5)
                p.close()
                c.drawPath(p, fill=1, stroke=0)


def column_widths(headers):
    if len(headers) == 2:
        return [CONTENT_W * .30, CONTENT_W * .70]
    first = headers[0]
    if first == '时间':
        ratios = [.15, .43, .42]
    elif first == '角色':
        ratios = [.19, .49, .32]
    elif first.startswith('物料'):
        ratios = [.23, .32, .45]
    else:
        ratios = [.22, .37, .41]
    return [CONTENT_W * r for r in ratios]


def make_table(rows, compact=False):
    data = []
    for i, row in enumerate(rows):
        style = STYLES['thead' if i == 0 else 'table']
        if compact:
            style = ParagraphStyle(f'{style.name}Compact', parent=style, fontSize=8.2, leading=12.1)
        data.append([Paragraph(markup(cell), style) for cell in row])
    t = Table(data, colWidths=column_widths(rows[0]), repeatRows=1, hAlign='LEFT')
    rules = [
        ('BACKGROUND', (0, 0), (-1, 0), TEAL),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 6 if compact else 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6 if compact else 7),
        ('LINEBELOW', (0, 0), (-1, 0), .4, TEAL),
        ('LINEBELOW', (0, 1), (-1, -1), .4, LINE),
    ]
    for i in range(1, len(rows)):
        if i % 2 == 0:
            rules.append(('BACKGROUND', (0, i), (-1, i), PALE))
    t.setStyle(TableStyle(rules))
    return t


def parse_page(text, compact=False):
    lines = text.strip().splitlines()
    result = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', x) for x in cells):
                    rows.append(cells)
                i += 1
            result.extend([make_table(rows, compact=compact), Spacer(1, 7 if compact else 9)])
            continue
        if line.startswith('![面对面六人桌高隔间候选布点]'):
            result.extend([SeatingDiagram(), Spacer(1, 5)])
        elif line.startswith('# '):
            result.append(Paragraph(markup(line[2:]), STYLES['title']))
        elif line.startswith('## '):
            result.append(Paragraph(markup(line[3:]), STYLES['h2']))
        elif line.startswith('### '):
            result.append(Paragraph(markup(line[4:]), STYLES['h3']))
        else:
            name = 'reference' if line.startswith(('http', '[1]', '[2]', '[3]', '[4]')) else 'body'
            if line.startswith(('图1：', '项目提案修订稿')):
                name = 'caption'
            style = STYLES[name]
            if compact and name == 'body':
                style = ParagraphStyle('BodyCompact', parent=style, fontSize=9.2, leading=14.4, spaceAfter=5)
            result.append(Paragraph(markup(line), style))
        i += 1
    return result


def page_chrome(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(TEAL)
    canvas.rect(0, PAGE_H - 8, PAGE_W, 8, fill=1, stroke=0)
    canvas.setFont('CJK', 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(MARGIN, PAGE_H - 30, 'DEV112P | 图书馆多座位占用检测与离座延时管理')
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 30, '方案修订稿 v2')
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(.5)
    canvas.line(MARGIN, 41, PAGE_W - MARGIN, 41)
    canvas.setFont('CJK', 7.5)
    canvas.drawString(MARGIN, 27, '六人桌高隔间 | 节点数量与性能须经实测确认 | 2026-10-29')
    canvas.drawRightString(PAGE_W - MARGIN, 27, str(doc.page))
    canvas.restoreState()


def main():
    pages = SOURCE.read_text(encoding='utf-8').split('<!-- PAGEBREAK -->')
    doc = BaseDocTemplate(str(TARGET), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                          topMargin=48, bottomMargin=55,
                          title='基于DEV112P的图书馆多座位占用检测与离座延时管理系统 - 项目提案修订稿',
                          author='项目小组', subject='高隔间六人桌、多节点采集与逐座位管理')
    frame = Frame(MARGIN, 55, CONTENT_W, PAGE_H - 104, leftPadding=0, rightPadding=0,
                  topPadding=0, bottomPadding=0)
    doc.addPageTemplates(PageTemplate(id='main', frames=[frame], onPage=page_chrome))
    story = []
    for n, page in enumerate(pages):
        if n:
            story.append(PageBreak())
        story.extend(parse_page(page, compact=n == len(pages) - 1))
    doc.build(story)
    from reportlab.pdfgen.canvas import Canvas
    diagram_canvas = Canvas(str(ROOT / 'work' / 'seating_diagram.pdf'), pagesize=(CONTENT_W, 178))
    SeatingDiagram().drawOn(diagram_canvas, 0, 0)
    diagram_canvas.showPage()
    diagram_canvas.save()
    from pypdf import PdfReader
    reader = PdfReader(TARGET)
    for i, p in enumerate(reader.pages, 1):
        txt = p.extract_text() or ''
        print(f'PAGE {i}: {len(txt)} chars; first content: {txt.splitlines()[2:4]}')
    print(f'EXPECTED_PAGES={len(pages)} ACTUAL_PAGES={len(reader.pages)}')
    print(f'PDF_BYTES={TARGET.stat().st_size}')


if __name__ == '__main__':
    main()
