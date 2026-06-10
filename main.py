import io
import re
import zipfile
from pathlib import Path

import fitz  # PyMuPDF
from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="PDF2MD", docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def index():
    return FileResponse("static/index.html")


def pdf_to_markdown(pdf_bytes: bytes, filename: str) -> str:
    """Convert PDF bytes to clean Markdown."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    md_parts: list[str] = []

    for page_num, page in enumerate(doc, 1):
        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]

        page_lines: list[str] = []

        for block in blocks:
            if block["type"] != 0:  # skip images
                continue

            for line in block["lines"]:
                spans = line["spans"]
                if not spans:
                    continue

                line_text = ""
                line_size = 0
                is_bold = False

                for span in spans:
                    text = span["text"]
                    size = span["size"]
                    flags = span["flags"]

                    line_size = max(line_size, size)
                    if flags & 2 ** 4:  # bold
                        is_bold = True

                    line_text += text

                line_text = line_text.strip()
                if not line_text:
                    continue

                # Heading detection by font size
                if line_size >= 20:
                    line_text = f"# {line_text}"
                elif line_size >= 16:
                    line_text = f"## {line_text}"
                elif line_size >= 13 and is_bold:
                    line_text = f"### {line_text}"
                elif is_bold and len(line_text) < 120:
                    line_text = f"**{line_text}**"

                page_lines.append(line_text)

        if page_lines:
            md_parts.append("\n".join(page_lines))

    doc.close()

    # Join pages with separator
    raw_md = "\n\n---\n\n".join(md_parts)

    # Clean up excessive whitespace
    raw_md = re.sub(r"\n{4,}", "\n\n\n", raw_md)
    raw_md = re.sub(r"[ \t]+\n", "\n", raw_md)

    return raw_md.strip()


@app.post("/convert")
async def convert_pdfs(files: list[UploadFile] = File(...)):
    """Convert one or more PDFs to Markdown. Returns ZIP if multiple files."""
    results: list[tuple[str, str]] = []

    for f in files:
        if not f.filename or not f.filename.lower().endswith(".pdf"):
            continue
        pdf_bytes = await f.read()
        md_name = Path(f.filename).stem + ".md"
        md_content = pdf_to_markdown(pdf_bytes, f.filename)
        results.append((md_name, md_content))

    if not results:
        return {"error": "Nenhum PDF válido enviado."}

    # Single file → return .md directly
    if len(results) == 1:
        name, content = results[0]
        return StreamingResponse(
            io.BytesIO(content.encode("utf-8")),
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{name}"'},
        )

    # Multiple files → return .zip
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in results:
            zf.writestr(name, content)
    zip_buffer.seek(0)

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="converted.zip"'},
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
