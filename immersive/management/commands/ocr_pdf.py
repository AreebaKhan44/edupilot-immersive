"""OCR a scanned PDF from the command line (handy for a whole 400-page book; results are cached for the upload form).

   python manage.py ocr_pdf Book_2_8th_Ed.pdf --pages 9-120 --out book.txt
"""
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from immersive.services import ocr


class Command(BaseCommand):
    help = "OCR the chosen pages of a scanned PDF (cached) and optionally write the text to a file."

    def add_arguments(self, parser):
        parser.add_argument("pdf")
        parser.add_argument("--pages", default="", help="e.g. 9-120 or 1,5,9-20 or all (default: first EDUPILOT_OCR_MAX_PAGES)")
        parser.add_argument("--lang", default="en", help="en | ur | hi")
        parser.add_argument("--out", default="", help="write the text here")

    def handle(self, *a, **o):
        path = Path(o["pdf"])
        if not path.exists():
            raise CommandError(f"{path} not found")
        try:
            pages, info = ocr.ocr_pdf(path.read_bytes(), o["pages"], o["lang"], progress=lambda n, t: self.stdout.write(f"\rOCR {n}/{t}", ending=""))
        except ocr.OCRUnavailable as exc:
            raise CommandError(str(exc))
        self.stdout.write("\n" + ocr.describe(info))
        text = "\n\n".join(f"--- page {i + 1} ---\n{t}" for i, t in enumerate(pages) if t)
        if o["out"]:
            Path(o["out"]).write_text(text, encoding="utf-8")
            self.stdout.write(f"Text written to {o['out']}")
        else:
            self.stdout.write(text[:3000])
