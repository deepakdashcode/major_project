from jinja2 import Environment, FileSystemLoader
from xhtml2pdf import pisa
import os
import logging
import io
from minio_client import minio_client
from dotenv import load_dotenv
load_dotenv()


TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "templates")

env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))


logger = logging.getLogger(__name__)

def generate_pdf(data, output_path):
    logger.info("Rendering HTML from template")
    template = env.get_template("financial_report.html")
    html_content = template.render(data)

    logger.info("Converting HTML to PDF")
    with open(output_path, "wb") as pdf_file:
        result = pisa.CreatePDF(html_content, dest=pdf_file)

    if result.err:
        raise Exception("PDF generation failed")



def generate_pdf_and_upload(data, object_name: str):
    logger.info("Rendering HTML from template")
    template = env.get_template("financial_report.html")
    html_content = template.render(data)

    logger.info("Generating PDF in memory")
    pdf_buffer = io.BytesIO()

    result = pisa.CreatePDF(
        html_content,
        dest=pdf_buffer
    )

    if result.err:
        raise Exception("PDF generation failed")

    pdf_buffer.seek(0)

    logger.info("Uploading PDF to MinIO")
    minio_client.put_object(
        bucket_name=os.getenv("MINIO_BUCKET"),
        object_name=object_name,   # e.g. reports/job_id/user_id.pdf
        data=pdf_buffer,
        length=len(pdf_buffer.getvalue()),
        content_type="application/pdf"
    )

    logger.info(f"PDF uploaded successfully: {object_name}")
