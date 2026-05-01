from fastapi import FastAPI, BackgroundTasks, Header, HTTPException, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timezone
import uuid

from .database import get_db, engine, Base
from .models import Watermark
from .schemas import HealthResponse, ExportResponse, WatermarkResponse
from .export_service import execute_export_job

app = FastAPI()

@app.get("/health", response_model=HealthResponse)
def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc)
    }

@app.get("/exports/watermark", response_model=WatermarkResponse)
def get_watermark(
    x_consumer_id: str = Header(..., alias="X-Consumer-ID"),
    db: Session = Depends(get_db)
):
    watermark = db.query(Watermark).filter(Watermark.consumer_id == x_consumer_id).first()
    if not watermark:
        raise HTTPException(status_code=404, detail="Watermark not found")
    
    return {
        "consumerId": watermark.consumer_id,
        "lastExportedAt": watermark.last_exported_at
    }

@app.post("/exports/full", response_model=ExportResponse, status_code=202)
def full_export(
    background_tasks: BackgroundTasks,
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    job_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    output_filename = f"full_{x_consumer_id}_{timestamp}.csv"
    
    background_tasks.add_task(execute_export_job, job_id, x_consumer_id, "full", output_filename)
    
    return {
        "jobId": job_id,
        "status": "started",
        "exportType": "full",
        "outputFilename": output_filename
    }

@app.post("/exports/incremental", response_model=ExportResponse, status_code=202)
def incremental_export(
    background_tasks: BackgroundTasks,
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    job_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    output_filename = f"incremental_{x_consumer_id}_{timestamp}.csv"
    
    background_tasks.add_task(execute_export_job, job_id, x_consumer_id, "incremental", output_filename)
    
    return {
        "jobId": job_id,
        "status": "started",
        "exportType": "incremental",
        "outputFilename": output_filename
    }

@app.post("/exports/delta", response_model=ExportResponse, status_code=202)
def delta_export(
    background_tasks: BackgroundTasks,
    x_consumer_id: str = Header(..., alias="X-Consumer-ID")
):
    job_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    output_filename = f"delta_{x_consumer_id}_{timestamp}.csv"
    
    background_tasks.add_task(execute_export_job, job_id, x_consumer_id, "delta", output_filename)
    
    return {
        "jobId": job_id,
        "status": "started",
        "exportType": "delta",
        "outputFilename": output_filename
    }
