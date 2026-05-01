import logging
import time
import json
import csv
import os
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from .database import SessionLocal
from .models import User, Watermark

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

def log_event(event_name: str, **kwargs):
    log_data = {"event": event_name, "timestamp": datetime.now(timezone.utc).isoformat()}
    log_data.update(kwargs)
    logger.info(json.dumps(log_data))

def get_operation_type(is_deleted: bool, created_at: datetime, updated_at: datetime) -> str:
    if is_deleted:
        return "DELETE"
    # To handle precision issues, if diff is small (e.g. less than 1 second), consider it INSERT
    if (updated_at - created_at).total_seconds() < 1:
        return "INSERT"
    return "UPDATE"

def execute_export_job(job_id: str, consumer_id: str, export_type: str, output_filename: str):
    log_event("Export job started", jobId=job_id, consumerId=consumer_id, exportType=export_type)
    start_time = time.time()
    
    db: Session = SessionLocal()
    try:
        # Determine the watermark
        watermark = db.query(Watermark).filter(Watermark.consumer_id == consumer_id).first()
        if watermark:
            last_exported_at = watermark.last_exported_at
            if last_exported_at.tzinfo is None:
                last_exported_at = last_exported_at.replace(tzinfo=timezone.utc)
        else:
            last_exported_at = datetime.min.replace(tzinfo=timezone.utc)
        
        # Build query based on export_type
        query = db.query(User)
        
        if export_type == "full":
            query = query.filter(User.is_deleted == False)
        elif export_type == "incremental":
            query = query.filter(User.updated_at > last_exported_at, User.is_deleted == False)
        elif export_type == "delta":
            query = query.filter(User.updated_at > last_exported_at)
        else:
            raise ValueError(f"Unknown export type: {export_type}")
            
        # Order by updated_at to maintain CDC sequence
        query = query.order_by(User.updated_at.asc())
        
        # Stream results
        filepath = os.path.join("/app/output", output_filename)
        
        rows_exported = 0
        max_updated_at = last_exported_at
        
        with open(filepath, "w", newline="") as csvfile:
            writer = csv.writer(csvfile)
            
            # Write headers
            if export_type == "delta":
                writer.writerow(["operation", "id", "name", "email", "created_at", "updated_at", "is_deleted"])
            else:
                writer.writerow(["id", "name", "email", "created_at", "updated_at", "is_deleted"])
            
            # Fetch in chunks to avoid memory bloat
            # Using yield_per to stream results
            for user in query.yield_per(1000):
                rows_exported += 1
                
                # Make tz-aware for sqlite tests
                user_created_at = user.created_at
                user_updated_at = user.updated_at
                if user_created_at.tzinfo is None:
                    user_created_at = user_created_at.replace(tzinfo=timezone.utc)
                if user_updated_at.tzinfo is None:
                    user_updated_at = user_updated_at.replace(tzinfo=timezone.utc)
                    
                # Format timestamps for CSV
                created_iso = user_created_at.isoformat()
                updated_iso = user_updated_at.isoformat()
                
                if export_type == "delta":
                    operation = get_operation_type(user.is_deleted, user_created_at, user_updated_at)
                    writer.writerow([operation, user.id, user.name, user.email, created_iso, updated_iso, user.is_deleted])
                else:
                    writer.writerow([user.id, user.name, user.email, created_iso, updated_iso, user.is_deleted])
                
                if user_updated_at > max_updated_at:
                    max_updated_at = user_updated_at
        
        # Atomically update watermark
        if rows_exported > 0:
            if not watermark:
                watermark = Watermark(consumer_id=consumer_id, last_exported_at=max_updated_at)
                db.add(watermark)
            else:
                watermark.last_exported_at = max_updated_at
                watermark.updated_at = datetime.now(timezone.utc)
            db.commit()
            
        duration = time.time() - start_time
        log_event("Export job completed", jobId=job_id, consumerId=consumer_id, exportType=export_type, rowsExported=rows_exported, duration=duration)
        
    except Exception as e:
        db.rollback()
        log_event("Export job failed", jobId=job_id, consumerId=consumer_id, exportType=export_type, error=str(e))
    finally:
        db.close()
