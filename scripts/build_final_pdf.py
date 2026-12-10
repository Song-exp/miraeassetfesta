# 최종 기술 제안서(본문/final/*.md) → 합본 md → HTML → PDF.
#
# 쓰는 법  ./.venv/Scripts/python.exe scripts/build_final_pdf.py
# 산출     docs/기술제안서/본문/최종_기술제안서.md · .html · .pdf
#
# build_bond_pdf.py 와 같은 조판(맑은 고딕 · A4 · python-markdown · headless Chrome).
# 그림은 figures/*.svg 를 인라인으로 심는다. 장(# 01. …)마다 페이지를 나눈다.
import io, os, re, sys, subprocess, shutil, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
import markdown  # noqa: E402

SRC_DIR = "docs/기술제안서/본문/final"
OUT_MD = "docs/기술제안서/본문/최종_기술제안서.md"
OUT_HTML = "docs/기술제안서/본문/최종_기술제안서.html"
OUT_PDF = "docs/기술제안서/본문/최종_기술제안서.pdf"
FIG_DIR = "docs/기술제안서"
ORDER = ["00_01.md", "02_1.md", "02_2.md", "02_3.md", "03_04.md", "05.md", "06.md"]

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
]

CSS = """
@page { size: A4; margin: 20mm 17mm 20mm 17mm; }
html { font-size: 9.8pt; }
body { font-family: "Malgun Gothic", "맑은 고딕", "Apple SD Gothic Neo", sans-serif; color: #1a1a1a;
       line-height: 1.54; word-break: keep-all; max-width: 100%; margin: 0; }
h1 { font-size: 19pt; margin: 0 0 12pt; padding-bottom: 5pt; border-bottom: 2px solid #1a1a1a; page-break-before: always; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 13.5pt; margin: 16pt 0 6pt; }
h3 { font-size: 11pt; margin: 12pt 0 5pt; color: #333; }
p  { margin: 0 0 7pt; text-align: justify; }
blockquote { margin: 0 0 10pt; padding: 7pt 11pt; border-left: 3px solid #999; background: #f7f7f7; color: #444; font-size: 9.2pt; }
blockquote p { margin: 0 0 3pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 10pt; font-size: 8.5pt; page-break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 2.5pt 4.5pt; vertical-align: top; }
th { background: #efefef; font-weight: bold; }
code { font-family: Consolas, "D2Coding", monospace; font-size: 8.6pt; background: #f2f2f2; padding: 0 3pt; border-radius: 2px; }
pre { background: #f5f5f5; border: 1px solid #ddd; padding: 7pt 9pt; font-size: 8.4pt; line-height: 1.42;
      overflow-x: hidden; white-space: pre-wrap; word-break: break-all; page-break-inside: avoid; margin: 5pt 0 11pt; }
pre code { background: none; padding: 0; }
figure { margin: 9pt 0 12pt; text-align: center; page-break-inside: avoid; }
figure svg { max-width: 100%; height: auto; max-height: 52mm; }
figcaption { font-size: 8.8pt; color: #555; margin-top: 3pt; }
hr { border: 0; border-top: 1px solid #ccc; margin: 14pt 0; }
ol, ul { margin: 0 0 7pt; padding-left: 18pt; }
.cover { text-align: center; padding-top: 110pt; page-break-after: always; }
.cover h1 { border: 0; font-size: 24pt; page-break-before: avoid; line-height: 1.4; }
.cover .sub { font-size: 12.5pt; color: #444; margin-top: 8pt; }
.cover .meta { font-size: 10pt; color: #666; margin-top: 60pt; line-height: 1.8; }
.toc { page-break-after: always; }
.toc h2 { border: 0; }
.toc table { font-size: 10pt; }
"""

COVER = """
<div class="cover">
  <h1>관계형 금융상품 마스터 위의<br/>온톨로지 접지 질의응답</h1>
  <div class="sub">값은 사전에서, 없는 것은 선언에서, 규칙은 강제되며, 모델은 복사만 한다</div>
  <div class="meta">
    국내채권 · 국내/해외 ETF · 공모펀드<br/>
    데이터 as-of 2026-08-22 · 판정 기준일 2026-08-24 · 실측 2026-09-06<br/>
    HyperCLOVA X (HCX-005) · 단일 턴
  </div>
</div>
<div class="toc">
<h2>목차</h2>
<table>
<tr><td>01</td><td>전체 아키텍처 및 특화기능 — 처리 구조 · 언어모델의 네 오류 · 차별점 둘</td></tr>
<tr><td>02</td><td>제안 방법 — 2.1 데이터 의미 파악과 수집 / 2.2 온톨로지 엔지니어링 / 2.3 검색 방법론</td></tr>
<tr><td>03</td><td>시스템 구성도 — 의도 파악 · 정보 탐색 · 조회식 생성 · 답변 생성</td></tr>
<tr><td>04</td><td>주요 기능 흐름도 — 질의 유형별 처리 순서</td></tr>
<tr><td>05</td><td>기대효과 및 확장성 — [1부] 네 오류 대응과 현업 적용 / [2부] 확장성</td></tr>
<tr><td>06</td><td>부록 — 스키마 명세 · 선언 발췌 · 지식그래프 통계 · API · 재현 절차 · 인용표</td></tr>
</table>
</div>"""


def inline_figures(html: str) -> str:
    def repl(m):
        attrs = m.group(1)
        src = re.search(r'src="([^"]+)"', attrs).group(1)
        alt_m = re.search(r'alt="([^"]*)"', attrs)
        alt = alt_m.group(1) if alt_m else ""
        path = os.path.join(FIG_DIR, src)
        if not os.path.exists(path):
            return f'<p style="color:#b00">[그림 없음: {src}]</p>'
        svg = io.open(path, encoding="utf-8").read()
        svg = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg)
        return f"<figure>{svg}<figcaption>{alt}</figcaption></figure>"
    return re.sub(r'<p>\s*<img([^>]*?)/?>\s*</p>', repl, html)


def assemble() -> str:
    parts = []
    for name in ORDER:
        p = os.path.join(SRC_DIR, name)
        parts.append(io.open(p, encoding="utf-8").read().rstrip("\n") + "\n\n")
    return "".join(parts)


def build_html(md_text: str) -> str:
    # 첫 줄 제목·메타 인용문은 표지가 대신한다
    md_text = re.sub(r"^# 기술 제안서 — [^\n]*\n\n> [^\n]*\n\n", "", md_text, count=1)
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
    body = inline_figures(body)
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<title>기술 제안서 — 관계형 금융상품 마스터 위의 온톨로지 접지 질의응답</title><style>{CSS}</style></head>
<body>{COVER}{body}</body></html>"""


def find_chrome():
    for c in CHROME_CANDIDATES:
        if os.path.exists(c):
            return c
    return shutil.which("chrome") or shutil.which("chromium")


def main():
    md_text = assemble()
    io.open(OUT_MD, "w", encoding="utf-8", newline="\n").write(md_text)
    print(f"MD   → {OUT_MD} ({len(md_text):,}자 · {len(md_text.encode('utf-8')):,}B)")
    html = build_html(md_text)
    io.open(OUT_HTML, "w", encoding="utf-8").write(html)
    print(f"HTML → {OUT_HTML} ({len(html):,}자)")

    chrome = find_chrome()
    if not chrome:
        print("Chrome 을 찾지 못해 PDF 는 건너뜀 (HTML 만 생성)")
        return 1
    url = "file:///" + os.path.abspath(OUT_HTML).replace("\\", "/")
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
           "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
           "--virtual-time-budget=5000",
           f"--print-to-pdf={os.path.abspath(OUT_PDF)}", url]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if os.path.exists(OUT_PDF):
        try:
            from pypdf import PdfReader
            n = len(PdfReader(OUT_PDF).pages)
        except Exception:
            n = "?"
        print(f"PDF  → {OUT_PDF} ({os.path.getsize(OUT_PDF):,} bytes · {n} pages)")
        return 0
    print("PDF 생성 실패:", r.stderr[-800:])
    return 1


if __name__ == "__main__":
    sys.exit(main())
