"""OCR for scanned PDFs (pages that are only pictures, no text layer).

Why: a scanned textbook has no text, so pypdf returns "" for every page and the upload used to stop with
"Not enough text found (scanned PDF? try pasting the text)".  Now such a PDF is read with Tesseract OCR.

Needs (only for scanned PDFs):   pip install pypdfium2 pytesseract     +   the Tesseract program itself
   Windows : winget install UB-Mannheim.TesseractOCR        (or the installer from github.com/UB-Mannheim/tesseract)
   Ubuntu  : sudo apt install tesseract-ocr                  (add tesseract-ocr-urd for Urdu, tesseract-ocr-hin for Hindi)
   Mac     : brew install tesseract
If tesseract.exe is not on PATH set  TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe  in .env.

OCR is slow (about 2-4 s per page), so:
  * only the pages you ask for are read (`9-60`, `1,5,9-20`), default = the first EDUPILOT_OCR_MAX_PAGES pages;
  * every OCR'd page is cached on disk (media/ocr_cache/<sha1 of the pdf>/<page>.txt), so asking for more pages
    later, or uploading the same book again, never repeats work.
"""
import hashlib
import io
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.conf import settings

log = logging.getLogger(__name__)

MIN_CHARS_PER_PAGE = 40          # a page with fewer characters than this has no usable text layer
LANG_CODES = {"en": "eng", "ur": "urd+eng", "hi": "hin+eng"}


class OCRUnavailable(RuntimeError):
    """OCR packages / the Tesseract program are not installed. The message tells the teacher what to install."""


# ------------------------------------------------------------------ helpers
def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def parse_page_spec(spec, total):
    """'9-60, 70, 75-80' -> sorted list of 1-based page numbers inside 1..total. '' -> []. 'all' -> every page."""
    spec = (spec or "").strip().lower()
    if not spec:
        return []
    if spec in ("all", "*"):
        return list(range(1, total + 1))
    out = set()
    for part in re.split(r"[,\s;]+", spec):
        m = re.fullmatch(r"(\d+)(?:\s*[-–:]\s*(\d+))?", part)
        if not m:
            raise ValueError(f"Page range '{part}' is not valid. Use e.g. 9-60 or 1,5,9-20.")
        a = int(m.group(1)); b = int(m.group(2) or a)
        if b < a:
            a, b = b, a
        out.update(range(max(a, 1), min(b, total) + 1))
    return sorted(out)


def looks_scanned(data: bytes, sample=12) -> bool:
    """True when (almost) none of the sampled pages has a text layer."""
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data))
    n = len(reader.pages)
    if n == 0:
        return False
    idx = sorted({int(i * (n - 1) / max(sample - 1, 1)) for i in range(min(sample, n))})
    with_text = 0
    for i in idx:
        try:
            if len((reader.pages[i].extract_text() or "").strip()) >= MIN_CHARS_PER_PAGE:
                with_text += 1
        except Exception:  # noqa: BLE001
            pass
    return with_text <= max(0, len(idx) // 6)


def page_count(data: bytes) -> int:
    from pypdf import PdfReader
    return len(PdfReader(io.BytesIO(data)).pages)


def _cache_dir(key):
    d = Path(settings.MEDIA_ROOT) / "ocr_cache" / key
    d.mkdir(parents=True, exist_ok=True)
    return d


def _tools():
    try:
        import pypdfium2 as pdfium
        import pytesseract
    except Exception as exc:  # noqa: BLE001
        raise OCRUnavailable("This PDF is scanned (pictures only), so it needs OCR. Install it with:  pip install pypdfium2 pytesseract  "
                             "and install the Tesseract program (Windows: winget install UB-Mannheim.TesseractOCR). "
                             "Or paste the text instead.") from exc
    cmd = os.environ.get("TESSERACT_CMD") or getattr(settings, "EDUPILOT_TESSERACT_CMD", "")
    if not cmd and os.name == "nt":
        for guess in (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"):
            if os.path.exists(guess):
                cmd = guess
                break
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        pytesseract.get_tesseract_version()
    except Exception as exc:  # noqa: BLE001
        raise OCRUnavailable("The Tesseract program was not found. Windows: winget install UB-Mannheim.TesseractOCR, then add "
                             "TESSERACT_CMD=C:\\Program Files\\Tesseract-OCR\\tesseract.exe to .env. Ubuntu: sudo apt install tesseract-ocr.") from exc
    return pdfium, pytesseract


def _lang_for(language, pytesseract):
    want = LANG_CODES.get((language or "en")[:2].lower(), "eng")
    try:
        have = set(pytesseract.get_languages(config=""))
    except Exception:  # noqa: BLE001
        return "eng"
    use = [c for c in want.split("+") if c in have]
    return "+".join(use) or "eng"


# ------------------------------------------------------------------ cleaning
def clean_ocr(text: str) -> str:
    """Light clean-up of Tesseract output: join hyphenated line breaks, drop lines that are only symbols / 1-2 stray characters."""
    text = text.replace("\x0c", "\n")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    keep = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            keep.append("")
            continue
        letters = sum(ch.isalnum() for ch in s)
        if letters < 2 and len(s) < 6:
            continue                       # "|", "=", "—" ... margin lines, rulers, bullets
        if letters / max(len(s), 1) < 0.35 and len(s) > 8:
            continue                       # decoration read as punctuation soup
        keep.append(s)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()


# ------------------------------------------------------------------ main entry
def ocr_pdf(data: bytes, page_spec="", language="en", progress=None):
    """OCR the wanted pages of a scanned PDF.

    Returns (pages, info).  pages[i] is the text of page i+1 ('' for pages that were not read, so page numbers stay right);
    info = {total, done: [page numbers read], from_cache, spec, truncated, empty}."""
    pdfium, pytesseract = _tools()
    total = page_count(data)
    wanted = parse_page_spec(page_spec, total)
    max_pages = int(getattr(settings, "EDUPILOT_OCR_MAX_PAGES", 40))
    truncated = False
    if not wanted:
        wanted = list(range(1, min(total, max_pages) + 1))
        truncated = total > len(wanted)
    elif len(wanted) > int(getattr(settings, "EDUPILOT_OCR_HARD_LIMIT", 400)):
        raise ValueError(f"Too many pages for one upload ({len(wanted)}). Please choose at most "
                         f"{getattr(settings, 'EDUPILOT_OCR_HARD_LIMIT', 400)} pages, e.g. one chapter at a time.")
    key = sha1(data)
    cdir = _cache_dir(key)
    lang = _lang_for(language, pytesseract)
    dpi = int(getattr(settings, "EDUPILOT_OCR_DPI", 150))
    psm = str(getattr(settings, "EDUPILOT_OCR_PSM", 3))
    cfg = f"--oem 1 --psm {psm} -c preserve_interword_spaces=1"
    pages = [""] * total
    done, cached = [], 0
    todo = []
    for p in wanted:
        f = cdir / f"{p}.{lang.replace('+', '_')}.txt"
        if f.exists():
            pages[p - 1] = f.read_text(encoding="utf-8", errors="ignore")
            done.append(p)
            cached += 1
        else:
            todo.append(p)

    if todo:
        pdf = pdfium.PdfDocument(data)
        try:
            # render sequentially (pdfium is not thread safe), recognise in parallel (tesseract is a separate process)
            workers = max(1, int(getattr(settings, "EDUPILOT_OCR_WORKERS", 0)) or (os.cpu_count() or 1))
            os.environ.setdefault("OMP_THREAD_LIMIT", "1")

            def recognise(item):
                p, img = item
                txt = pytesseract.image_to_string(img, lang=lang, config=cfg)
                return p, clean_ocr(txt)

            batch_size = workers * 2          # render a few pages, recognise them, repeat: 400 pages never sit in memory
            finished = 0
            with ThreadPoolExecutor(max_workers=workers) as ex:
                for i in range(0, len(todo), batch_size):
                    items = []
                    for p in todo[i:i + batch_size]:
                        page = pdf[p - 1]
                        items.append((p, page.render(scale=dpi / 72).to_pil().convert("L")))
                        page.close()
                    for p, txt in ex.map(recognise, items):
                        pages[p - 1] = txt
                        done.append(p)
                        (cdir / f"{p}.{lang.replace('+', '_')}.txt").write_text(txt, encoding="utf-8")
                        finished += 1
                        if progress:
                            progress(finished, len(todo))
        finally:
            pdf.close()
    done.sort()
    empty = [p for p in done if len(pages[p - 1]) < MIN_CHARS_PER_PAGE]
    info = {"total": total, "done": done, "from_cache": cached, "spec": page_spec or "", "truncated": truncated,
            "empty": empty, "lang": lang}
    return pages, info


def describe(info) -> str:
    """One line for the teacher: what was read."""
    done = info["done"]
    if not done:
        return "OCR read no pages."
    rng = f"{done[0]}-{done[-1]}" if len(done) > 1 else str(done[0])
    msg = f"OCR read {len(done)} page(s) ({rng}) of {info['total']}"
    if info.get("from_cache"):
        msg += f", {info['from_cache']} already cached"
    msg += "."
    if info.get("truncated"):
        msg += (f" Only the first {len(done)} pages were read to keep the upload quick - to read other pages, upload again and type a "
                f"page range (e.g. {done[-1] + 1}-{min(info['total'], done[-1] + len(done))}); finished pages are cached.")
    return msg
