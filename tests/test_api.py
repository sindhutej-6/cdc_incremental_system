import os
import csv
from unittest.mock import patch

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "timestamp" in response.json()

def test_get_watermark_found(client):
    response = client.get("/exports/watermark", headers={"X-Consumer-ID": "test-consumer"})
    assert response.status_code == 200
    assert response.json()["consumerId"] == "test-consumer"

def test_get_watermark_not_found(client):
    response = client.get("/exports/watermark", headers={"X-Consumer-ID": "unknown-consumer"})
    assert response.status_code == 404

def test_full_export(client):
    response = client.post("/exports/full", headers={"X-Consumer-ID": "test-consumer-2"})
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "started"
    assert data["exportType"] == "full"
    assert data["jobId"] is not None

def test_incremental_export(client):
    response = client.post("/exports/incremental", headers={"X-Consumer-ID": "test-consumer"})
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "started"
    assert data["exportType"] == "incremental"

def test_delta_export(client):
    response = client.post("/exports/delta", headers={"X-Consumer-ID": "test-consumer"})
    assert response.status_code == 202
    data = response.json()
    assert data["status"] == "started"
    assert data["exportType"] == "delta"

# Since execute_export_job runs as a background task, the endpoint tests only check if the task is accepted.
# We can also write a direct test for the execute_export_job logic.
def test_execute_export_job_logic(db_session, tmpdir):
    from app.export_service import execute_export_job
    
    # We need to mock os.path.join to write to our tmpdir instead of /app/output
    with patch('os.path.join', return_value=str(tmpdir.join("test_full.csv"))), patch('app.export_service.SessionLocal', return_value=db_session):
        execute_export_job("job-123", "new-consumer", "full", "test_full.csv")
    
    # Verify file was created
    assert os.path.exists(str(tmpdir.join("test_full.csv")))
    
    # Read CSV and verify contents
    with open(str(tmpdir.join("test_full.csv")), newline='') as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header == ["id", "name", "email", "created_at", "updated_at", "is_deleted"]
        
        rows = list(reader)
        # Should contain 2 rows (Alice and Bob, since Charlie is deleted)
        assert len(rows) == 2
        
    # Verify watermark was created
    from app.models import Watermark
    watermark = db_session.query(Watermark).filter_by(consumer_id="new-consumer").first()
    assert watermark is not None
