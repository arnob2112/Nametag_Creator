from flask import Flask, render_template, request, send_file, after_this_request
from docx import Document
from docx2pdf import convert
import os
import uuid
import pythoncom  # COM initialization

app = Flask(__name__)

TEMPLATE_DOCX = "Nametag - Printable - Previous.docx"
TEMP_FOLDER = "temp"
os.makedirs(TEMP_FOLDER, exist_ok=True)


def replace_in_paragraphs(paragraphs, replacements):
    for paragraph in paragraphs:
        # Run-based replacement (keeps formatting)
        for run in paragraph.runs:
            for old, new in replacements.items():
                if old in run.text:
                    run.text = run.text.replace(old, new)

        # Fallback for split runs (numbers / serial issue)
        original_text = "".join(run.text for run in paragraph.runs)
        updated_text = original_text

        for old, new in replacements.items():
            updated_text = updated_text.replace(old, new)

        # Write back ONLY if changed
        if paragraph.runs and updated_text != original_text:
            paragraph.runs[0].text = updated_text
            for run in paragraph.runs[1:]:
                run.text = ""

def clean_paragraph_spacing(paragraphs):
    for paragraph in paragraphs:
        for run in paragraph.runs:
            run.text = run.text.replace("   ", " ").replace("  ", " ")

def replace_text(doc, replacements):
    replace_in_paragraphs(doc.paragraphs, replacements)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                replace_in_paragraphs(cell.paragraphs, replacements)

    # Clean extra spaces
    clean_paragraph_spacing(doc.paragraphs)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                clean_paragraph_spacing(cell.paragraphs)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # 👤 User inputs (RIGHT side)
        rank = request.form["rank"].upper()
        name_bn = request.form["name_bn"]
        name_en = request.form["name_en"].upper()
        pl = request.form["pl"].upper()
        serial = request.form["serial"].rstrip(".") + "."  # ensure single dot
        oc_no = request.form["oc_no"]

        # FIXED LEFT → USER RIGHT
        replacements = {
            "OC": rank,
            "এহসান": name_bn,
            "EHSHAN": name_en,
            "M-4(A)": pl,
            "7.": serial,
            "14299": oc_no
        }

        uid = str(uuid.uuid4())
        temp_docx = os.path.join(TEMP_FOLDER, f"{uid}.docx")
        temp_pdf = os.path.join(TEMP_FOLDER, f"{uid}.pdf")

        # Load template and replace
        doc = Document(TEMPLATE_DOCX)
        replace_text(doc, replacements)
        doc.save(temp_docx)

        # Initialize COM and convert DOCX → PDF
        pythoncom.CoInitialize()
        try:
            convert(temp_docx, temp_pdf)
        finally:
            pythoncom.CoUninitialize()

        os.remove(temp_docx)  # Remove DOCX immediately

        # Delete PDF after sending
        @after_this_request
        def remove_file(response):
            try:
                if os.path.exists(temp_pdf):
                    os.remove(temp_pdf)
            except Exception as e:
                print(f"Error deleting temp PDF: {e}")
            return response

        return send_file(
            temp_pdf,
            as_attachment=True,
            download_name=f"{name_en} - Nametag.pdf"
        )

    return render_template("index.html")


if __name__ == "__main__":
    app.run(debug=True)
