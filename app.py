import io
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pymupdf
import pymupdf4llm
import streamlit as st
from PIL import Image, ImageOps

st.set_page_config(page_title="PDF Toolkit", page_icon="⚡", layout="centered")

# ---------- Neon theme (cyan + hot pink on deep navy) ----------
CYAN = "#00F0FF"
PINK = "#FF2BD6"
NAVY = "#0B1020"

st.markdown(
    f"""
    <style>
    .stApp {{
        background: radial-gradient(circle at 15% 0%, #16245a 0%, {NAVY} 45%, #060914 100%);
    }}
    [data-testid="stSidebar"] {{
        background: #0d1430; border-right: 1px solid rgba(0,240,255,.25);
    }}
    .hero {{ text-align: center; padding: 1.5rem 0 .5rem; }}
    .hero h1 {{
        font-size: 3rem; font-weight: 800; margin: 0;
        background: linear-gradient(90deg, {CYAN}, #ffffff 45%, {PINK});
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }}
    .hero p {{ color: #b9cdf0; font-size: 1.1rem; margin-top: .4rem; }}
    .chips {{ display: flex; gap: .6rem; justify-content: center; flex-wrap: wrap; margin: 1rem 0 1rem; }}
    .chip {{
        padding: .35rem .9rem; border-radius: 999px; font-weight: 600; font-size: .9rem;
        color: #fff; border: 1px solid {CYAN}; background: rgba(0,240,255,.08);
        box-shadow: 0 0 12px rgba(0,240,255,.25);
    }}
    .chip.pink {{ border-color: {PINK}; background: rgba(255,43,214,.10);
        box-shadow: 0 0 12px rgba(255,43,214,.3); }}
    .glow-card {{
        text-align: center; padding: 1.4rem; border-radius: 18px; color: #dff6ff;
        border: 1px solid rgba(255,43,214,.55); background: rgba(255,43,214,.07);
        box-shadow: 0 0 24px rgba(255,43,214,.25);
    }}
    [data-testid="stFileUploader"] section {{
        border: 2px dashed {CYAN}; border-radius: 18px;
        background: rgba(0,240,255,.06); box-shadow: 0 0 22px rgba(0,240,255,.18);
    }}
    .stButton > button[kind="primary"] {{
        background: linear-gradient(90deg, {CYAN}, {PINK});
        color: {NAVY}; font-weight: 800; border: none; border-radius: 14px;
        padding: .7rem 1rem; box-shadow: 0 0 22px rgba(255,43,214,.45);
        transition: transform .15s ease, box-shadow .15s ease;
    }}
    .stButton > button[kind="primary"]:hover:not(:disabled) {{
        transform: translateY(-2px) scale(1.02); box-shadow: 0 0 32px rgba(0,240,255,.7);
    }}
    .stDownloadButton > button {{
        border: 1.5px solid {CYAN}; color: {CYAN}; background: transparent;
        border-radius: 12px; font-weight: 700;
    }}
    .stDownloadButton > button:hover {{
        background: rgba(0,240,255,.12); box-shadow: 0 0 18px rgba(0,240,255,.5);
        color: #fff; border-color: {CYAN};
    }}
    .stProgress > div > div > div > div {{
        background-image: linear-gradient(90deg, {CYAN}, {PINK});
        box-shadow: 0 0 14px rgba(255,43,214,.6);
    }}
    [data-testid="stExpander"] {{
        border: 1px solid rgba(0,240,255,.35); border-radius: 14px;
        background: rgba(255,255,255,.03);
    }}
    [data-testid="stMetricValue"] {{ color: {CYAN}; }}
    @keyframes floaty {{
        0%, 100% {{ transform: translateY(0); }}
        50% {{ transform: translateY(-9px); }}
    }}
    @keyframes pulse-glow {{
        0%, 100% {{ box-shadow: 0 0 18px rgba(0,240,255,.35), 0 0 30px rgba(255,43,214,.20); }}
        50% {{ box-shadow: 0 0 28px rgba(255,43,214,.55), 0 0 44px rgba(0,240,255,.35); }}
    }}
    .icon-row {{ display: flex; justify-content: center; gap: 1.1rem; font-size: 2.8rem; margin-bottom: .2rem; }}
    .icon-row span {{
        animation: floaty 2.6s ease-in-out infinite;
        filter: drop-shadow(0 0 10px rgba(0,240,255,.7));
    }}
    .icon-row span:nth-child(2) {{ animation-delay: .25s; filter: drop-shadow(0 0 10px rgba(255,43,214,.8)); }}
    .icon-row span:nth-child(3) {{ animation-delay: .5s; }}
    .icon-row span:nth-child(4) {{ animation-delay: .75s; filter: drop-shadow(0 0 10px rgba(255,43,214,.8)); }}
    .icon-row span:nth-child(5) {{ animation-delay: 1s; }}
    .student-banner {{
        text-align: center; padding: 1.2rem 1.4rem; margin: .6rem 0 1.2rem;
        border-radius: 20px; color: #fff; line-height: 1.55;
        border: 2px solid transparent;
        background:
            linear-gradient(#0f1838, #0f1838) padding-box,
            linear-gradient(90deg, {CYAN}, {PINK}) border-box;
        animation: pulse-glow 3s ease-in-out infinite;
    }}
    .student-banner .big {{ font-size: 1.35rem; font-weight: 800; color: {CYAN}; }}
    .student-banner b {{ color: {PINK}; }}
    .big-icon {{ font-size: 2.6rem; display: block; margin-bottom: .3rem;
        animation: floaty 2.6s ease-in-out infinite; }}
    .footer-msg {{
        text-align: center; margin: 2rem 0 .5rem; font-size: 1.15rem; font-weight: 700;
        background: linear-gradient(90deg, {CYAN}, {PINK});
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }}
    .stTabs [data-baseweb="tab"] {{ font-weight: 700; font-size: 1.05rem; }}
    .stTabs [aria-selected="true"] {{ color: {CYAN}; }}
    .stTabs [data-baseweb="tab-highlight"] {{
        background: linear-gradient(90deg, {CYAN}, {PINK}); height: 3px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

for _k in ("md_results", "office_results"):
    st.session_state.setdefault(_k, {})
st.session_state.setdefault("img_result", None)


# ---------- Generic helpers ----------
def file_key(f) -> str:
    return f"{f.name}_{f.size}"


def make_zip(files: dict) -> bytes:
    """files: {filename: bytes or str}"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    return buffer.getvalue()


def empty_card(text: str, icon: str = "📂"):
    st.markdown(
        f'<div class="glow-card"><span class="big-icon">{icon}</span>{text}</div>',
        unsafe_allow_html=True,
    )


def center_button(label, key, disabled=False):
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        return st.button(
            label, key=key, type="primary", disabled=disabled, use_container_width=True
        )


# ---------- PDF -> Markdown ----------
def convert_pdf(uploaded_file, slide_headings=True, skip_images=True, on_progress=None) -> str:
    """Convert a PDF page by page so we can report real progress."""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp:
        temp.write(uploaded_file.getvalue())
        temp_path = temp.name

    kwargs = {"page_chunks": True}
    if skip_images:
        kwargs["ignore_images"] = True

    doc = pymupdf.open(temp_path)
    try:
        total_pages = doc.page_count
        parts = []
        for i in range(total_pages):
            try:
                chunks = pymupdf4llm.to_markdown(doc, pages=[i], **kwargs)
            except TypeError:
                kwargs.pop("ignore_images", None)
                chunks = pymupdf4llm.to_markdown(doc, pages=[i], **kwargs)
            text = chunks[0]["text"].strip() if chunks else ""
            parts.append(f"## Page {i + 1}\n\n{text}" if slide_headings else text)
            if on_progress:
                on_progress((i + 1) / total_pages, i + 1, total_pages)
    finally:
        doc.close()
        os.remove(temp_path)

    separator = "\n\n---\n\n" if slide_headings else "\n\n"
    return separator.join(parts)


def clean_markdown(text: str) -> str:
    text = re.sub(
        r"<!-- Start of picture text -->.*?<!-- End of picture text -->",
        "", text, flags=re.DOTALL,
    )
    text = re.sub(r"~~<mark>.*?</mark>~~", "", text)
    text = re.sub(r"^#*\s*[\u3040-\u30ff\u4e00-\u9fff]+\s*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def md_name(pdf_name: str) -> str:
    return Path(pdf_name).stem + ".md"


def md_tab():
    with st.expander("⚙️ Settings"):
        preview_chars = st.slider("Preview length (characters)", 500, 10000, 3000, 500, key="md_prev")
        slide_headings = st.checkbox(
            "Add a heading for each page/slide", value=True, key="md_head",
            help="Keeps every slide separate. Better for AI.",
        )
        skip_images = st.checkbox(
            "Ignore text inside images", value=True, key="md_skip",
            help="Tries to skip text from book covers and photos.",
        )
        clean_noise = st.checkbox(
            "Remove image noise (recommended)", value=True, key="md_clean",
            help="Deletes text blocks from images and stray symbols.",
        )
        if st.button("🔄 Re-convert all files", key="md_reset"):
            st.session_state.md_results = {}
            st.rerun()

    files = st.file_uploader(
        "Drop your PDF files here", type=["pdf"], accept_multiple_files=True,
        key="md_up", label_visibility="collapsed",
    )
    if not files:
        empty_card("<b>Drag and drop</b> one or more PDFs above to turn them into Markdown.", "📚")
        return

    keys = {file_key(f) for f in files}
    st.session_state.md_results = {k: v for k, v in st.session_state.md_results.items() if k in keys}
    results = st.session_state.md_results
    pending = [f for f in files if file_key(f) not in results]

    st.write("")
    clicked = center_button(
        f"🚀 Convert {len(pending)} file(s)" if pending else "✅ All files converted",
        "md_go", disabled=not pending,
    )

    if clicked:
        total_files = len(pending)
        bar = st.progress(0.0, text="⚡ Getting ready...")
        for idx, f in enumerate(pending):

            def update(frac, page, n, name=f.name, idx=idx):
                bar.progress(
                    (idx + frac) / total_files,
                    text=f"⚡ {name} · page {page}/{n} · file {idx + 1} of {total_files}",
                )

            try:
                text = convert_pdf(f, slide_headings, skip_images, update)
                if clean_noise:
                    text = clean_markdown(text)
                results[file_key(f)] = {"name": f.name, "text": text, "error": None}
            except Exception as e:
                results[file_key(f)] = {"name": f.name, "text": "", "error": str(e)}
        bar.progress(1.0, text="✅ All done!")
        st.toast("Conversion finished", icon="✅")

    done = {k: v for k, v in results.items() if not v["error"]}
    if done:
        st.divider()
        st.subheader("✨ Your Markdown files")
        if len(done) > 1:
            st.download_button(
                "📦 Download all (.zip)",
                data=make_zip({md_name(v["name"]): v["text"] for v in done.values()}),
                file_name="markdown_files.zip", mime="application/zip",
                use_container_width=True, key="md_zip",
            )

    for key, item in results.items():
        if item["error"]:
            st.error(f"❌ {item['name']}: conversion failed. {item['error']}")
            continue
        text = item["text"]
        with st.expander(f"📄 {item['name']}", expanded=len(results) == 1):
            m1, m2, m3 = st.columns(3)
            m1.metric("Characters", f"{len(text):,}")
            m2.metric("Words", f"{len(text.split()):,}")
            m3.metric("Lines", f"{text.count(chr(10)) + 1:,}")
            tab_preview, tab_raw = st.tabs(["👁️ Preview", "📝 Raw Markdown"])
            with tab_preview:
                st.markdown(text[:preview_chars])
                if len(text) > preview_chars:
                    st.caption(f"Showing the first {preview_chars:,} characters. Download for everything.")
            with tab_raw:
                st.code(text[:preview_chars], language="markdown")
            st.download_button(
                "⬇️ Download Markdown", data=text, file_name=md_name(item["name"]),
                mime="text/markdown", key=f"md_dl_{key}", use_container_width=True,
            )


# ---------- Word / PowerPoint / Excel -> PDF ----------
def find_soffice():
    for name in ("soffice", "libreoffice"):
        path = shutil.which(name)
        if path:
            return path
    for path in (
        r"C:\Program Files\LibreOffice\program\soffice.exe",
        r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if os.path.exists(path):
            return path
    return None


SOFFICE = find_soffice()
OFFICE_TYPES = ["docx", "doc", "pptx", "ppt", "xlsx", "xls", "odt", "odp", "ods", "rtf"]


def office_to_pdf(uploaded_file) -> bytes:
    suffix = Path(uploaded_file.name).suffix.lower()
    tmp = tempfile.mkdtemp()
    try:
        src = Path(tmp) / f"input{suffix}"
        src.write_bytes(uploaded_file.getvalue())
        out_dir = Path(tmp) / "out"
        out_dir.mkdir()
        profile = Path(tmp) / "profile"  # private profile: no clash with an open LibreOffice
        cmd = [
            SOFFICE, f"-env:UserInstallationDir={profile.as_uri()}",
            "--headless", "--norestore", "--convert-to", "pdf",
            "--outdir", str(out_dir), str(src),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        pdf = out_dir / "input.pdf"
        if not pdf.exists():
            raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "No PDF was produced.")
        return pdf.read_bytes()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def pdf_info(data: bytes):
    """Return (page_count, PNG preview of page 1)."""
    with pymupdf.open(stream=data, filetype="pdf") as d:
        pages = d.page_count
        png = d[0].get_pixmap(dpi=70).tobytes("png") if pages else None
    return pages, png


def show_pdf_result(name, data, key):
    pages, png = pdf_info(data)
    with st.expander(f"📄 {name}", expanded=False):
        c1, c2 = st.columns(2)
        c1.metric("Pages", pages)
        c2.metric("Size", f"{len(data) / 1024:,.0f} KB")
        if png:
            st.image(png, caption="First page preview", use_container_width=True)
        st.download_button(
            "⬇️ Download PDF", data=data, file_name=name, mime="application/pdf",
            key=key, use_container_width=True,
        )


def office_tab():
    if not SOFFICE:
        st.warning(
            "**LibreOffice is not installed.** It does the conversion. "
            "Install it free from libreoffice.org, then restart this app."
        )

    files = st.file_uploader(
        "Drop Word, PowerPoint or Excel files here", type=OFFICE_TYPES,
        accept_multiple_files=True, key="office_up", label_visibility="collapsed",
    )
    if not files:
        empty_card("<b>Drag and drop</b> Word, PowerPoint or Excel files to turn them into PDF.", "📝")
        return

    keys = {file_key(f) for f in files}
    st.session_state.office_results = {
        k: v for k, v in st.session_state.office_results.items() if k in keys
    }
    results = st.session_state.office_results
    pending = [f for f in files if file_key(f) not in results]

    st.write("")
    clicked = center_button(
        f"🚀 Convert {len(pending)} file(s) to PDF" if pending else "✅ All files converted",
        "office_go", disabled=(not pending) or (not SOFFICE),
    )

    if clicked:
        total = len(pending)
        bar = st.progress(0.0, text="⚡ Starting LibreOffice (the first file takes longer)...")
        for idx, f in enumerate(pending):
            bar.progress(idx / total, text=f"⚡ Converting {f.name} · file {idx + 1} of {total}")
            try:
                data = office_to_pdf(f)
                results[file_key(f)] = {"name": Path(f.name).stem + ".pdf", "data": data, "error": None}
            except Exception as e:
                results[file_key(f)] = {"name": f.name, "data": b"", "error": str(e)}
            bar.progress((idx + 1) / total, text=f"⚡ Finished {idx + 1} of {total}")
        bar.progress(1.0, text="✅ All done!")
        st.toast("Conversion finished", icon="✅")

    done = {k: v for k, v in results.items() if not v["error"]}
    if done:
        st.divider()
        st.subheader("✨ Your PDF files")
        if len(done) > 1:
            st.download_button(
                "📦 Download all (.zip)",
                data=make_zip({v["name"]: v["data"] for v in done.values()}),
                file_name="converted_pdfs.zip", mime="application/zip",
                use_container_width=True, key="office_zip",
            )
    for key, item in results.items():
        if item["error"]:
            st.error(f"❌ {item['name']}: conversion failed. {item['error']}")
        else:
            show_pdf_result(item["name"], item["data"], f"office_dl_{key}")


# ---------- Images -> PDF ----------
def prepare_image(f):
    """Return (bytes, (width, height)). Original JPEG/PNG bytes are kept
    untouched (no quality loss) unless the photo must be rotated."""
    data = f.getvalue()
    img = Image.open(io.BytesIO(data))
    fmt = img.format
    orientation = img.getexif().get(274, 1)
    if orientation != 1 or fmt not in ("JPEG", "PNG"):
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "L", "RGBA"):
            has_alpha = "transparency" in img.info or img.mode in ("P", "LA")
            img = img.convert("RGBA" if has_alpha else "RGB")
        buf = io.BytesIO()
        if img.mode == "RGBA":
            img.save(buf, "PNG")
        else:
            img.save(buf, "JPEG", quality=95, subsampling=0)
        data = buf.getvalue()
    return data, img.size


def images_to_pdf(files, a4=False):
    doc = pymupdf.open()
    try:
        for f in files:
            data, (w, h) = prepare_image(f)
            if a4:
                pw, ph = (595, 842) if h >= w else (842, 595)
                margin = 24
                box = pymupdf.Rect(margin, margin, pw - margin, ph - margin)
                scale = min(box.width / w, box.height / h)
                iw, ih = w * scale, h * scale
                x0 = box.x0 + (box.width - iw) / 2
                y0 = box.y0 + (box.height - ih) / 2
                rect = pymupdf.Rect(x0, y0, x0 + iw, y0 + ih)
            else:
                pw, ph = w * 72 / 150, h * 72 / 150  # page = image size (150 dpi)
                rect = pymupdf.Rect(0, 0, pw, ph)
            page = doc.new_page(width=pw, height=ph)
            page.insert_image(rect, stream=data)
        pages = doc.page_count
        return doc.tobytes(garbage=3, deflate=True), pages
    finally:
        doc.close()


def images_tab():
    with st.expander("⚙️ Settings", expanded=True):
        merge = st.checkbox("Merge all images into one PDF", value=True, key="img_merge")
        sort_names = st.checkbox("Sort by file name", value=False, key="img_sort")
        page_mode = st.radio(
            "Page size",
            ["Same size as the image (best quality)", "A4 with margins"],
            key="img_mode",
        )

    files = st.file_uploader(
        "Drop your images here", type=["jpg", "jpeg", "png", "webp", "bmp", "tiff", "gif"],
        accept_multiple_files=True, key="img_up", label_visibility="collapsed",
    )
    if not files:
        empty_card("<b>Drag and drop</b> JPG, PNG or other images to turn them into a PDF.", "🖼️")
        return

    if sort_names:
        files = sorted(files, key=lambda f: f.name.lower())
    a4 = page_mode.startswith("A4")

    st.image([f.getvalue() for f in files], width=100, caption=[f.name for f in files])

    signature = (tuple(file_key(f) for f in files), merge, a4)
    st.write("")
    clicked = center_button(f"🚀 Create PDF from {len(files)} image(s)", "img_go")

    if clicked:
        bar = st.progress(0.0, text="⚡ Getting ready...")
        items = []
        try:
            if merge:
                bar.progress(0.5, text=f"⚡ Building one PDF from {len(files)} image(s)...")
                data, pages = images_to_pdf(files, a4)
                items.append({"name": "merged_images.pdf", "data": data, "pages": pages})
            else:
                for idx, f in enumerate(files):
                    bar.progress(idx / len(files), text=f"⚡ {f.name} · {idx + 1} of {len(files)}")
                    data, pages = images_to_pdf([f], a4)
                    items.append({"name": Path(f.name).stem + ".pdf", "data": data, "pages": pages})
            bar.progress(1.0, text="✅ All done!")
            st.session_state.img_result = {"sig": signature, "items": items, "error": None}
            st.toast("PDF created", icon="✅")
        except Exception as e:
            st.session_state.img_result = {"sig": signature, "items": [], "error": str(e)}

    res = st.session_state.img_result
    if res and res["sig"] == signature:
        st.divider()
        if res["error"]:
            st.error(f"❌ Could not create the PDF. {res['error']}")
            return
        st.subheader("✨ Your PDF")
        if len(res["items"]) > 1:
            st.download_button(
                "📦 Download all (.zip)",
                data=make_zip({i["name"]: i["data"] for i in res["items"]}),
                file_name="images_as_pdf.zip", mime="application/zip",
                use_container_width=True, key="img_zip",
            )
        for n, item in enumerate(res["items"]):
            show_pdf_result(item["name"], item["data"], f"img_dl_{n}")


# ---------- Sidebar ----------
with st.sidebar:
    st.header("ℹ️ Status")
    if SOFFICE:
        st.success("LibreOffice found: Word, PowerPoint and Excel conversion is ready.")
    else:
        st.error("LibreOffice not found: Word/PowerPoint → PDF is disabled.")
    st.divider()
    st.caption(
        "Tips:\n\n"
        "• Word/PowerPoint → PDF looks best when the fonts used are installed.\n\n"
        "• Images keep their original quality when the page size matches the image.\n\n"
        "• Scanned PDFs may need OCR before converting to Markdown."
    )

# ---------- Hero ----------
st.markdown(
    """
    <div class="hero">
        <div class="icon-row"><span>🎓</span><span>📚</span><span>⚡</span><span>📝</span><span>🚀</span></div>
        <h1>PDF Toolkit</h1>
        <p>Convert PDFs to Markdown, and Word, PowerPoint and images to PDF.</p>
    </div>
    <div class="student-banner">
        <div class="big">🎓 Welcome, students!</div>
        Need your course in another format? Drop your files,
        click <b>Convert</b>, and download the result.<br>
        <b>Simple, fast and free.</b> Good luck with your studies! 💪<br>
        🔒 <small>Your files are processed temporarily and never stored.</small>
    </div>
    <div class="chips">
        <span class="chip">1 · Choose a tool</span>
        <span class="chip pink">2 · Upload &amp; convert</span>
        <span class="chip">3 · Download</span>
    </div>
    """,
    unsafe_allow_html=True,
)

tab1, tab2, tab3 = st.tabs(["📚 PDF → Markdown", "📝 Word / PPT → PDF", "🖼️ Images → PDF"])
with tab1:
    md_tab()
with tab2:
    office_tab()
with tab3:
    images_tab()

CONTACT_EMAIL = "dailytrendyus@gmail.com"  # <-- replace with your real email

with st.expander("🔒 Privacy & ⚖️ Terms of use"):
    st.markdown(
        f"""
**Privacy**
- Your files are processed **temporarily** on the server and are **not saved** by this app.
  They are removed when you close or refresh the page.
- The owner of this app does not read, collect, sell or share your files.
- This app runs on **Streamlit Community Cloud**, a third-party service that may keep
  technical logs (for example visit times). Please read their privacy policy.
- **Do not upload confidential or sensitive documents** (ID cards, bank or medical
  papers, private contracts).

**Terms of use**
- This tool is provided **"as is"**, free of charge and **without any warranty**.
  Conversions can contain mistakes or layout differences, so always check the result.
- You are responsible for the files you upload. Only upload files you have the right to
  use, and do not use this tool for illegal content or to infringe copyright.
- To the maximum extent allowed by law, the owner is not liable for any loss or damage
  resulting from the use of this tool, or from its unavailability.
- These terms may change at any time.

**Contact:** {dailytrendyus@gmail.com}
"""
    )

st.markdown(
    '<div class="footer-msg">🌟 Good luck with your studies and exams! 🌟</div>',
    unsafe_allow_html=True,
)
