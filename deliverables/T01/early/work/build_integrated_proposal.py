from pathlib import Path
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, PageBreak
from pypdf import PdfReader
import build_revised_proposal as base

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs' / 'DEV112P_多座位占用与坐姿提醒_整合预案_v3.md'
TARGET = SOURCE.with_suffix('.pdf')


def chrome(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(base.TEAL)
    canvas.rect(0, base.PAGE_H - 8, base.PAGE_W, 8, fill=1, stroke=0)
    canvas.setFont('CJK', 8)
    canvas.setFillColor(base.MUTED)
    canvas.drawString(base.MARGIN, base.PAGE_H - 30, 'DEV112P | 多座位占用管理与坐姿识别提醒')
    canvas.drawRightString(base.PAGE_W - base.MARGIN, base.PAGE_H - 30, '整合预案 v3')
    canvas.setStrokeColor(base.LINE)
    canvas.setLineWidth(.5)
    canvas.line(base.MARGIN, 41, base.PAGE_W - base.MARGIN, 41)
    canvas.setFont('CJK', 7.5)
    canvas.drawString(base.MARGIN, 27, '高隔板六人桌 | 已订购1只装，先验证再扩展 | 2026-10-29')
    canvas.drawRightString(base.PAGE_W - base.MARGIN, 27, str(doc.page))
    canvas.restoreState()


pages = SOURCE.read_text(encoding='utf-8').split('<!-- PAGEBREAK -->')
doc = BaseDocTemplate(str(TARGET), pagesize=base.A4, leftMargin=base.MARGIN,
                      rightMargin=base.MARGIN, topMargin=48, bottomMargin=55,
                      title='DEV112P多座位占用管理与坐姿识别提醒系统 - 整合预案v3',
                      author='项目小组', subject='高隔间多座占用、三类粗坐姿和持续提醒')
frame = Frame(base.MARGIN, 55, base.CONTENT_W, base.PAGE_H - 104,
              leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates(PageTemplate(id='main', frames=[frame], onPage=chrome))
story = []
for i, p in enumerate(pages):
    if i:
        story.append(PageBreak())
    story.extend(base.parse_page(p, compact=(i in [3, 6, 7, 9, 10])))
doc.build(story)
r = PdfReader(TARGET)
for i, p in enumerate(r.pages, 1):
    t = p.extract_text() or ''
    print(f'PAGE {i}: chars={len(t)}')
print(f'EXPECTED_PAGES={len(pages)} ACTUAL_PAGES={len(r.pages)} BYTES={TARGET.stat().st_size}')
