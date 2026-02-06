import streamlit as st
from landingai_ade import Client
from dotenv import load_dotenv
import os
import json
from PIL import Image, ImageDraw
import tempfile
from rapidfuzz import fuzz

# --------------------
# Setup
# --------------------
load_dotenv()
client = Client(apikey=os.getenv("LANDINGAI_API_KEY"))

st.set_page_config(layout="wide")
st.title("📄 Document Extraction - Visual Verification")

# All supported file types by Landing AI
SUPPORTED_FILE_TYPES = [
    # PDF
    "pdf",
    # Images
    "jpeg", "jpg", "png", "apng", "bmp", "dcx", "dds", "dib", "gd", "gif", 
    "icns", "jp2", "pcx", "ppm", "psd", "tga", "tif", "tiff", "webp",
    # Text Documents
    "doc", "docx", "odt",
    # Presentations
    "odp", "ppt", "pptx",
    # Spreadsheets
    "csv", "xlsx"
]

uploaded_file = st.file_uploader(
    "Upload Invoice (PDF / Image / Document)",
    type=SUPPORTED_FILE_TYPES
)

# --------------------
# Color helper
# --------------------
def match_color(score):
    if score > 90:
        return "green"
    elif score > 70:
        return "orange"
    else:
        return "red"


# ==========================
# MAIN
# ==========================
if uploaded_file:

    # Save upload temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
        tmp.write(uploaded_file.read())
        temp_path = tmp.name

    # Parse using Landing AI
    with open(temp_path, "rb") as f:
        response = client.parse(
            document=f,
            model="dpt-2-latest"
        )

    parsed_data = response.model_dump()

    col1, col2 = st.columns(2)

    # ==========================
    # LEFT – IMAGE + DIFF OVERLAY
    # ==========================
    with col1:
        st.subheader("Invoice Comparison View")

        # Handle different file types for image conversion
        file_ext = os.path.splitext(uploaded_file.name)[1].lower().lstrip('.')
        
        # PDF files
        if file_ext == "pdf":
            from pdf2image import convert_from_path
            img = convert_from_path(temp_path)[0]
        
        # Image files (direct support)
        elif file_ext in ["jpeg", "jpg", "png", "apng", "bmp", "dcx", "dds", "dib", 
                          "gd", "gif", "icns", "jp2", "pcx", "ppm", "psd", "tga", 
                          "tif", "tiff", "webp"]:
            img = Image.open(temp_path).convert("RGB")
        
        # Document files (Word, OpenDocument, PowerPoint, Excel, CSV)
        # These need to be converted to image first - using pdf2image after conversion
        elif file_ext in ["doc", "docx", "odt", "odp", "ppt", "pptx", "xlsx", "csv"]:
            try:
                # Try to convert document to PDF first, then to image
                # For now, we'll create a placeholder or attempt basic rendering
                # Note: This requires additional libraries like unoconv or LibreOffice
                st.warning(f"📝 Document type '{file_ext}' detected. Visual overlay may be limited.")
                
                # Attempt to create a basic representation
                # For CSV/XLSX, we could render as table, but for visual validation
                # we'll skip the image overlay for these types
                if file_ext in ["csv", "xlsx"]:
                    st.info("📊 Spreadsheet files don't have visual preview. Showing extracted data only.")
                    img = None
                else:
                    # For doc/ppt files, attempt conversion if possible
                    try:
                        from pdf2image import convert_from_path
                        # This would work if the file was converted to PDF first
                        # For now, show a message
                        st.info(f"📄 Document preview not available for {file_ext}. Showing extracted data only.")
                        img = None
                    except:
                        img = None
            except Exception as e:
                st.warning(f"Could not generate preview for {file_ext} file: {str(e)}")
                img = None
        else:
            st.error(f"Unsupported file type: {file_ext}")
            img = None

        # Only draw overlay if we have an image
        if img is not None:
            draw = ImageDraw.Draw(img)

            # Build extracted readable text pool
            extracted_text = ""
            for c in parsed_data.get("chunks", []):
                extracted_text += c.get("markdown", "").lower()

            # Fuzzy match each OCR block
            for chunk in parsed_data.get("chunks", []):
                raw_text = chunk.get("text", "").lower().strip()
                bbox = chunk.get("grounding", {}).get("bbox")

                if not raw_text or not bbox:
                    continue

                similarity = fuzz.partial_ratio(raw_text, extracted_text)
                color = match_color(similarity)

                w, h = img.size
                x1, y1, x2, y2 = (
                    bbox[0] * w,
                    bbox[1] * h,
                    bbox[2] * w,
                    bbox[3] * h,
                )

                draw.rectangle(
                    [x1, y1, x2, y2],
                    outline=color,
                    width=3
                )

            st.image(img, width=600)
        else:
            st.info("👉 Visual preview not available. See extracted content on the right.")

    # ==========================
    # RIGHT – TEXT + JSON
    # ==========================
    with col2:
        st.subheader("Extracted Content")

        mode = st.selectbox(
            "View",
            ["Readable Extraction", "Raw JSON"]
        )

        if mode == "Raw JSON":
            st.json(parsed_data)

        else:
            # Build extracted text pool for comparison
            extracted_text = ""
            for c in parsed_data.get("chunks", []):
                extracted_text += c.get("markdown", "").lower()

            for chunk in parsed_data.get("chunks", []):
                text = chunk.get("markdown", "").strip()
                if not text:
                    continue

                similarity = fuzz.partial_ratio(
                    chunk.get("text", "").lower(),
                    extracted_text
                )

                color = match_color(similarity)

                st.markdown(
                    f"""
                    <div style="
                        padding:12px;
                        border-radius:8px;
                        border-left:6px solid {color};
                        background:#111;
                        margin-bottom:10px;
                    ">
                    {text}
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # Clean up temp file
    try:
        os.unlink(temp_path)
    except:
        pass