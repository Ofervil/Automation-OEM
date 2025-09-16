# lib/schemas.py
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

# Printer POST body
class PrinterModel(BaseModel):
    name: str
    printerSeries: str
    hostNameOrIp: str
    defaultPort: int
    printerModel: str
    connections: list


# Printer status response
class PrinterStatusModel(BaseModel):
    printerName: str
    connected: bool
    healthStatus: str
    healthStatusTimeStamp: Optional[datetime] = None

# Configuration settings response
class ConfigurationSettings(BaseModel):
    projectName: str
    controllerName: str
    controllerIdentity: str
    initialisationTimeUtc: datetime
    language: str
    status: str
    enabledTimeUtc: datetime
    communicationPort: int
    databaseHost: str
    sqlInstance: str
    sqlPortNumber: int
    databaseName: str
    useServiceCredentials: bool
    httpsEnabled: bool
    
#Controller status response
class ControllerStatus(BaseModel):
    projectName: str
    status: str
    version: str