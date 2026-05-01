from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional

class HealthResponse(BaseModel):
    status: str
    timestamp: datetime

class ExportResponse(BaseModel):
    jobId: str
    status: str
    exportType: str
    outputFilename: str

class WatermarkResponse(BaseModel):
    consumerId: str
    lastExportedAt: datetime
