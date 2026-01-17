import os
import uuid
from datetime import datetime
from dotenv import load_dotenv
from db import get_connection
from fetch_data import fetch_clients_for_task, group_data
from pdf_generator import generate_pdf, generate_pdf_and_upload
import logging
from utils import build_summary

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("worker.log")
    ]
)

logger = logging.getLogger(__name__)


PDF_OUTPUT_DIR = "./generated_pdfs"
os.makedirs(PDF_OUTPUT_DIR, exist_ok=True)


def create_job():
    job_id = str(uuid.uuid4())

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO jobs (
            job_id,
            job_name,
            scheduled_time,
            triggered_time,
            status
        )
        VALUES (%s, %s, NOW(), NOW(), %s)
    """, (job_id, "AUTO GENERATED JOB", "RUNNING"))

    conn.commit()
    cur.close()
    conn.close()

    return job_id


def create_job_task(job_id, start_index, end_index):
    task_id = str(uuid.uuid4())

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO job_tasks (
            task_id,
            job_id,
            task_number,
            start_index,
            end_index,
            status,
            started_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, NOW())
    """, (
        task_id,
        job_id,
        1,
        start_index,
        end_index,
        "RUNNING"
    ))

    conn.commit()
    cur.close()
    conn.close()

    return task_id


def insert_pdf_record(job_id, task_id, client_id, pdf_path, status):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO pdf_records (
            pdf_id,
            job_id,
            task_id,
            client_id,
            pdf_path,
            email_sent,
            status,
            generated_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        str(uuid.uuid4()),
        job_id,
        task_id,
        client_id,
        pdf_path,
        False,
        status,
        datetime.utcnow()
    ))

    conn.commit()
    cur.close()
    conn.close()


def insert_job_error(job_id, task_id, message):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO job_errors (
            error_id,
            job_id,
            task_id,
            error_message,
            error_time
        )
        VALUES (%s, %s, %s, %s, %s)
    """, (
        str(uuid.uuid4()),
        job_id,
        task_id,
        message,
        datetime.utcnow()
    ))

    conn.commit()
    cur.close()
    conn.close()


def complete_task(task_id):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE job_tasks
        SET status = %s, completed_at = NOW()
        WHERE task_id = %s
    """, ("COMPLETED", task_id))

    conn.commit()
    cur.close()
    conn.close()


def run_worker(start_index, end_index):
    logger.info(f"Worker started for range {start_index} - {end_index}")

    job_id = create_job()
    logger.info(f"Job created: {job_id}")

    task_id = create_job_task(job_id, start_index, end_index)
    logger.info(f"Task created: {task_id}")

    try:
        rows = fetch_clients_for_task(start_index, end_index)
        logger.info(f"Fetched {len(rows)} DB rows")

        client_data = group_data(rows)
        logger.info(f"Grouped into {len(client_data)} clients")

        for client_id, data in client_data.items():
            try:
                pdf_path = os.path.join(PDF_OUTPUT_DIR, f"{client_id}.pdf")
                logger.info(f"Generating PDF for client {client_id}")
                logger.debug(f"PDF path: {pdf_path}")
                summary = build_summary(data["investments"])

                # generate_pdf(
                #     data={
                #         "client": data["client"],
                #         "investments": data["investments"],
                #         "summary": summary
                #     },
                #     output_path=pdf_path
                # )
                
                # This is config of s3 storage
                object_name = f"{client_id}.pdf"

                generate_pdf_and_upload(
                    data={
                         "client": data["client"],
                         "investments": data["investments"],
                         "summary": summary
                     },
                    object_name=object_name
                )
                
                
                # Uncomment this for local
                
                # if not os.path.exists(pdf_path):
                #     raise Exception("PDF file not created")

                logger.info(f"PDF generated successfully: {pdf_path}")

                insert_pdf_record(
                    job_id,
                    task_id,
                    client_id,
                    pdf_path,
                    "GENERATED"
                )

            except Exception as e:
                logger.error(f"Failed to generate PDF for {client_id}: {e}")
                insert_pdf_record(
                    job_id,
                    task_id,
                    client_id,
                    "",
                    "FAILED"
                )
                insert_job_error(job_id, task_id, str(e))

        complete_task(task_id)
        logger.info(f"Task {task_id} completed successfully")

    except Exception as e:
        logger.critical(f"Worker failed: {e}")
        insert_job_error(job_id, task_id, f"TASK FAILED: {str(e)}")
        raise


if __name__ == "__main__":
    # Example launch
    START_INDEX = int(os.getenv("START_INDEX"))
    END_INDEX = int(os.getenv("END_INDEX"))
    run_worker(start_index=START_INDEX, end_index=END_INDEX)
