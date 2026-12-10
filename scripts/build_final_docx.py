# 최종 기술 제안서(본문/final/*.md) → Word(.docx).
#
# 쓰는 법  ./.venv/Scripts/python.exe scripts/build_final_docx.py
# 산출     docs/기술제안서/본문/최종_기술제안서.docx
#
# 조판 참조: 리서치 리포트 양식 — 주황 섹션 헤더 · 회색 캡션 바 · 남색 표 헤더 ·
# 상단 러닝 헤더(문서명/날짜) · 하단 우측 페이지 번호. 내용은 참조하지 않는다.
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC_DIR = "docs/기술제안서/본문/final"
OUT = "docs/기술제안서/본문/최종_기술제안서.docx"
ORDER = ["00_01.md", "02_1.md", "02_2.md", "02_3.md", "03_04.md", "05.md", "06.md"]

ORANGE = RGBColor(0xE8, 0x6B, 0x1B)
NAVY = RGBColor(0x1F, 0x38, 0x64)
GRAY_TXT = RGBColor(0x77, 0x77, 0x77)
BLACK = RGBColor(0x1A, 0x1A, 0x1A)
CAPTION_BG = "EFEFEF"
HEAD_BG = "1F3864"
BAND_BG = "F7F8FA"

FONT = "맑은 고딕"
MONO = "Consolas"

DOC_TITLE = "관계형 금융상품 마스터 위의 온톨로지 접지 질의응답"
DOC_DATE = "2026.9.6"


def set_font(run, name=FONT, size=10, bold=False, color=BLACK, mono=False):
    f = name if not mono else MONO
    run.font.name = f
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn('w:rFonts'))
    if rf is None:
        rf = OxmlElement('w:rFonts'); rpr.insert(0, rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rf.set(qn(a), f)


def shade(cell_or_par, hexcolor):
    el = cell_or_par._tc if hasattr(cell_or_par, '_tc') else cell_or_par._p.get_or_add_pPr()
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcolor)
    (el.get_or_add_tcPr() if hasattr(cell_or_par, '_tc') else el).append(sh)


def borders(table, color="C9CDD4", sz=4):
    tblPr = table._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), str(sz))
        e.set(qn('w:space'), '0'); e.set(qn('w:color'), color)
        b.append(e)
    tblPr.append(b)


def par_border_bottom(par, color, sz=8):
    pPr = par._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bt = OxmlElement('w:bottom')
    bt.set(qn('w:val'), 'single'); bt.set(qn('w:sz'), str(sz))
    bt.set(qn('w:space'), '2'); bt.set(qn('w:color'), color)
    pbdr.append(bt); pPr.append(pbdr)


def add_field(par, instr):
    r = par.add_run()
    fc = OxmlElement('w:fldChar'); fc.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = instr
    fc2 = OxmlElement('w:fldChar'); fc2.set(qn('w:fldCharType'), 'end')
    r._r.append(fc); r._r.append(it); r._r.append(fc2)
    return r


# ── 인라인 마크업(**굵게**, `코드`) → run 분해
TOKEN = re.compile(r'(\*\*.+?\*\*|`[^`]+`)')


def emit_runs(par, text, size=9.5, color=BLACK, base_bold=False):
    text = text.replace('<br>', ' ')
    for tok in TOKEN.split(text):
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**'):
            set_font(par.add_run(tok[2:-2]), size=size, bold=True, color=color)
        elif tok.startswith('`') and tok.endswith('`'):
            set_font(par.add_run(tok[1:-1]), size=size - 0.5, color=RGBColor(0x33, 0x44, 0x55), mono=True)
        else:
            set_font(par.add_run(tok), size=size, bold=base_bold, color=color)


def md_blocks(text):
    """마크다운을 블록 목록으로 — (kind, payload)"""
    lines = text.split('\n')
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith('```'):
            buf = []; i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                buf.append(lines[i]); i += 1
            i += 1; out.append(('code', '\n'.join(buf))); continue
        if ln.startswith('|') and i + 1 < len(lines) and re.match(r'^\|[\s:\-|]+\|$', lines[i + 1].strip()):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            del rows[1]
            out.append(('table', rows)); continue
        m = re.match(r'^(#{1,4})\s+(.*)$', ln)
        if m:
            out.append((f'h{len(m.group(1))}', m.group(2).strip())); i += 1; continue
        if ln.startswith('!['):
            mm = re.match(r'!\[(.*?)\]\((.*?)\)', ln)
            out.append(('figure', (mm.group(1), mm.group(2)))); i += 1; continue
        if ln.startswith('> '):
            out.append(('quote', ln[2:].strip())); i += 1; continue
        if ln.strip() == '---':
            i += 1; continue
        if ln.startswith('- '):
            out.append(('bullet', ln[2:].strip())); i += 1; continue
        if ln.strip():
            out.append(('para', ln.strip())); i += 1; continue
        i += 1
    return out


def caption_bar(doc, text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.cell(0, 0); shade(c, CAPTION_BG)
    c.paragraphs[0].paragraph_format.space_before = Pt(2)
    c.paragraphs[0].paragraph_format.space_after = Pt(2)
    emit_runs(c.paragraphs[0], text, size=9.5, color=NAVY, base_bold=True)
    borders(t, color="DDE1E6", sz=2)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def build():
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = FONT; st.font.size = Pt(9.5)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), FONT)
    pf = st.paragraph_format
    pf.space_after = Pt(4); pf.line_spacing = 1.24

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = Cm(1.6); sec.bottom_margin = Cm(1.5)
    sec.different_first_page_header_footer = True
    sec.header_distance = Cm(1.0); sec.footer_distance = Cm(1.0)

    # ── 표지
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
    set_font(p.add_run("Technical Proposal  |  " + DOC_DATE), size=11, color=GRAY_TXT)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(30)
    set_font(p.add_run("금융상품 질의응답 시스템"), size=9.5, color=GRAY_TXT)

    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(4)
    set_font(p.add_run("온톨로지 접지 "), size=26, bold=True, color=ORANGE)
    set_font(p.add_run("질의응답"), size=26, bold=True, color=NAVY)
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(24)
    set_font(p.add_run("관계형 금융상품 마스터 위에서 언어모델의 역할을 한정하는 설계"), size=12, color=RGBColor(0x44, 0x44, 0x44))

    for line in ["국내채권 · 국내/해외 ETF · 공모펀드",
                 "데이터 기준일 2026-08-22 · 판정 기준일 2026-08-24",
                 "모델 HyperCLOVA X (HCX-005) · 단일 턴"]:
        q = doc.add_paragraph(); q.paragraph_format.space_after = Pt(2)
        set_font(q.add_run(line), size=10, color=RGBColor(0x55, 0x55, 0x55))

    doc.add_paragraph().paragraph_format.space_after = Pt(18)
    caption_bar(doc, "목차")
    toc = [("01", "전체 아키텍처 및 특화기능 — 처리 구조 · 언어모델의 네 오류 · 차별점 둘"),
           ("02", "제안 방법 — 데이터 의미 파악과 수집 / 온톨로지 엔지니어링 / 검색 방법론"),
           ("03", "시스템 구성도 — 의도 파악 · 정보 탐색 · 조회식 생성 · 답변 생성"),
           ("04", "주요 기능 흐름도 — 질의 유형별 처리 순서"),
           ("05", "기대효과 및 확장성 — 네 오류 대응과 현업 적용 / 확장성"),
           ("06", "부록 — 스키마 명세 · 선언 발췌 · 지식그래프 통계 · API · 재현 절차")]
    t = doc.add_table(rows=len(toc), cols=2)
    t.autofit = False
    tblPr = t._tbl.tblPr
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    for r in range(len(toc)):
        t.cell(r, 0).width = Cm(1.5); t.cell(r, 1).width = Cm(15.9)
    for r, (n, ttl) in enumerate(toc):
        c0, c1 = t.cell(r, 0), t.cell(r, 1)
        c0.paragraphs[0].paragraph_format.space_after = Pt(1)
        c1.paragraphs[0].paragraph_format.space_after = Pt(1)
        set_font(c0.paragraphs[0].add_run(n), size=10, bold=True, color=ORANGE)
        set_font(c1.paragraphs[0].add_run(ttl), size=10)
    doc.add_page_break()

    # ── 러닝 헤더 / 푸터
    W = Cm(21) - sec.left_margin - sec.right_margin

    def two_col(container, left, right, page_field=False, rule=False):
        for para in list(container.paragraphs):
            para._p.getparent().remove(para._p)
        t = container.add_table(rows=1, cols=2, width=W)
        t.autofit = False
        lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); t._tbl.tblPr.append(lay)
        t.cell(0, 0).width = Cm(13.4); t.cell(0, 1).width = Cm(4.0)
        lp = t.cell(0, 0).paragraphs[0]; lp.paragraph_format.space_after = Pt(0)
        set_font(lp.add_run(left), size=8.5, color=GRAY_TXT)
        rp = t.cell(0, 1).paragraphs[0]; rp.paragraph_format.space_after = Pt(0)
        rp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if page_field:
            set_font(add_field(rp, " PAGE "), size=9.5, bold=True, color=NAVY)
        else:
            set_font(rp.add_run(right), size=8.5, color=GRAY_TXT)
        if rule:
            for ci in (0, 1):
                bd = OxmlElement('w:tcBorders')
                bt = OxmlElement('w:bottom')
                bt.set(qn('w:val'), 'single'); bt.set(qn('w:sz'), '4')
                bt.set(qn('w:space'), '0'); bt.set(qn('w:color'), 'D9D9D9')
                bd.append(bt); t.cell(0, ci)._tc.get_or_add_tcPr().append(bd)
        return t

    two_col(sec.header, DOC_TITLE, DOC_DATE, rule=True)
    two_col(sec.footer, "금융상품 질의응답 시스템 기술 제안서", "", page_field=True)


    # ── 본문
    first_h1 = True
    for name in ORDER:
        text = io.open(os.path.join(SRC_DIR, name), encoding='utf-8').read()
        text = re.sub(r'^# 기술 제안서 —[^\n]*\n\n> [^\n]*\n', '', text)
        blocks = md_blocks(text)
        for bi, (kind, payload) in enumerate(blocks):
            if kind == 'h1':
                if not first_h1:
                    doc.add_page_break()
                first_h1 = False
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(10)
                num, _, rest = payload.partition('. ')
                if rest and num.isdigit():
                    set_font(p.add_run(num + ". "), size=18, bold=True, color=ORANGE)
                    set_font(p.add_run(rest), size=18, bold=True, color=NAVY)
                else:
                    set_font(p.add_run(payload), size=18, bold=True, color=NAVY)
                par_border_bottom(p, "E86B1B", 12)
            elif kind == 'h2' and payload.startswith('['):
                t = doc.add_table(rows=1, cols=1)
                c = t.cell(0, 0); shade(c, "1F3864")
                pp = c.paragraphs[0]
                pp.paragraph_format.space_before = Pt(3); pp.paragraph_format.space_after = Pt(3)
                set_font(pp.add_run(payload), size=12, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
                borders(t, color="1F3864", sz=2)
                doc.add_paragraph().paragraph_format.space_after = Pt(4)
            elif kind == 'h2':
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(11); p.paragraph_format.space_after = Pt(5)
                set_font(p.add_run(payload), size=13, bold=True, color=ORANGE)
            elif kind == 'h3':
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(9); p.paragraph_format.space_after = Pt(3)
                set_font(p.add_run(payload), size=11, bold=True, color=NAVY)
            elif kind == 'h4':
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(3)
                set_font(p.add_run(payload), size=10, bold=True, color=RGBColor(0x33, 0x33, 0x33))
            elif kind == 'para':
                nxt = blocks[bi + 1][0] if bi + 1 < len(blocks) else ''
                bare = payload.startswith('**') and payload.endswith('**') and payload.count('**') == 2
                if bare and nxt == 'table':
                    caption_bar(doc, payload[2:-2])
                else:
                    p = doc.add_paragraph()
                    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                    emit_runs(p, payload)
            elif kind == 'bullet':
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.55)
                p.paragraph_format.space_after = Pt(3)
                set_font(p.add_run("■ "), size=7, color=ORANGE)
                emit_runs(p, payload)
            elif kind == 'quote':
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.4)
                emit_runs(p, payload, size=9, color=RGBColor(0x55, 0x55, 0x55))
            elif kind == 'figure':
                caption_bar(doc, payload[0])
            elif kind == 'code':
                t = doc.add_table(rows=1, cols=1)
                c = t.cell(0, 0); shade(c, "F5F6F7")
                pp = c.paragraphs[0]
                pp.paragraph_format.space_after = Pt(0)
                for k, ln in enumerate(payload.split('\n')):
                    if k:
                        pp = c.add_paragraph(); pp.paragraph_format.space_after = Pt(0)
                    pp.paragraph_format.line_spacing = 1.0
                    set_font(pp.add_run(ln), size=8.2, mono=True, color=RGBColor(0x22, 0x33, 0x44))
                borders(t, color="E2E5E9", sz=2)
                doc.add_paragraph().paragraph_format.space_after = Pt(2)
            elif kind == 'table':
                rows = payload
                ncol = max(len(r) for r in rows)
                t = doc.add_table(rows=len(rows), cols=ncol)
                t.autofit = True
                for ri, row in enumerate(rows):
                    for ci in range(ncol):
                        cell = t.cell(ri, ci)
                        val = row[ci] if ci < len(row) else ''
                        pp = cell.paragraphs[0]
                        pp.paragraph_format.space_before = Pt(1.5)
                        pp.paragraph_format.space_after = Pt(1.5)
                        pp.paragraph_format.line_spacing = 1.12
                        if ri == 0:
                            shade(cell, HEAD_BG)
                            trPr = t.rows[0]._tr.get_or_add_trPr()
                            if trPr.find(qn('w:tblHeader')) is None:
                                th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
                            emit_runs(pp, val, size=8.3, color=RGBColor(0xFF, 0xFF, 0xFF), base_bold=True)
                        else:
                            if ri % 2 == 0:
                                shade(cell, BAND_BG)
                            emit_runs(pp, val, size=8.3)
                borders(t)
                doc.add_paragraph().paragraph_format.space_after = Pt(2)

    doc.save(OUT)
    print(f"DOCX → {OUT} ({os.path.getsize(OUT):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(build())
