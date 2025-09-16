import os
import json
import random
import time
import requests
from requests.exceptions import RequestException
from typing import List, Type
from pydantic import BaseModel, ValidationError
from datetime import datetime
from lib import config
from lib.logger import logger
import requests



# ---------------------------
# HTTP helper
# ---------------------------

def sendRequest(
    method: str,
    endpoint: str = "",
    url: str = None,
    jsonBody: dict = None,
    context=None
) -> requests.Response:
    """
    If 'url' is provided, it is used directly. Otherwise, 'endpoint' is appended to context.baseUrl.
    Uses context for token, timeout, etc.
    """
    method = method.upper()
    finalUrl = url if url is not None else f"{context.baseUrl}{endpoint}"
    
    headers = {
        "Authorization": f"Bearer {context.apiToken}",
        "Content-Type": "application/json"
    }
    timeout = context.defaultTimeout
    context.lastRequestBody = jsonBody

    try:
        response = requests.request(
            method=method,
            url=finalUrl,
            headers=headers,
            json=jsonBody,
            timeout=timeout
        )
        logger.info(f"{method} {finalUrl} => {response.status_code}")
        return response
    except RequestException as e:
        logger.error(f"Request failed for {method} {finalUrl}: {e}")
        raise


# ---------------------------
# Conditional wait helper
# ---------------------------
def waitForResource(getRequestFunc, checkConditionFunc, context=None):
    timeout = context.defaultTimeout
    response = getRequestFunc(timeout=timeout) 
    if not checkConditionFunc(response):
        raise RuntimeError(f"Resource not ready after {timeout} seconds")
    return response


# ---------------------------
# Printer helpers
# ---------------------------
def generateRandomPrinterBodyToPost(context=None) -> dict:
    filePath = os.path.join(config.CONFIG_FOLDER, "printersInLab.json")
    with open(filePath, "r", encoding="utf-8") as f:
        printers = json.load(f)
    if not printers:
        raise Exception("No printers found")

    selectedPrinter = random.choice(printers)

    now = datetime.now()
    timestamp = now.strftime("%Y%m%d_%H%M%S")
    millis = int(now.microsecond / 1000)
    printerName = f"{selectedPrinter['series'].replace(' ', '')}_{timestamp}_{millis}"
    logger.info(f"Generated printerName: {printerName}")

    printerBody = {
        "printerName": printerName,
        "hostNameOrIp": selectedPrinter["ip"],
        "series": selectedPrinter["series"],
        "model": selectedPrinter["model"]
    }

    context.lastRegisteredPrinterName = printerName
    context.lastRequestBody = printerBody 

    return printerBody


def generateFakePrinter(context=None) -> dict:
    filePath = os.path.join(config.CONFIG_FOLDER, "printerSeriesModels.json")
    with open(filePath, "r", encoding="utf-8") as f:
        data = json.load(f)
    supportedPrinters = data.get("SupportedPrinters", [])
    if not supportedPrinters: 
        raise Exception("No supported printers found")

    printerRange = random.choice(supportedPrinters)
    printerSeries = printerRange.get("CILFRange")
    models = printerRange.get("Model", [])
    if not printerSeries or not models: 
        raise Exception(f"Invalid printer config: {printerRange}")

    printerModel = random.choice(models).get("CILFModel")
    timestamp = int(time.time())
    printerName = f"{printerSeries.replace(' ', '')}_{timestamp}"
    context.lastRegisteredPrinterName = printerName
    hostNameOrIp = f"10.0.{random.randint(1,254)}.{random.randint(1,254)}"
    return {
        "printerName": printerName,
        "hostNameOrIp": hostNameOrIp,
        "series": printerSeries,
        "model": printerModel
    }
    
    
def generateInvalidPrinterBody(context=None):
    printerName = "FakePrinter"
    context.lastRegisteredPrinterName = printerName
    return {
        "printerName": printerName,
        "hostNameOrIp": "192.168.1.250",
        "series": "WrongSeries",
        "model": "WrongModel"
    }


def generateDuplicatePrinterBody(context):
    if not context.lastRegisteredPrinterName:
        raise Exception("No registered printer found in context. Run a valid POST first.")

    duplicateBody = {
        "printerName": context.lastRegisteredPrinterName,
        "hostNameOrIp": "127.0.0.1",
        "series": "Ax-Series",
        "model": "Ax350i"
    }
    
    context.lastRequestBody = duplicateBody
    return duplicateBody


# ---------------------------
# Delete registered printers
# ---------------------------
def deleteRegisteredPrinters(context, continueOnError: bool = False) -> bool:
    response = sendRequest("GET", endpoint="/api/printers", context=context)
    printers = parseSafeResponse(response)

    for printer in printers:
        printerName = printer.get("printerName") or printer.get("name")
        if not printerName:
            logger.warning(f"Skipping printer with no name: {printer}")
            continue

        deleteUrl = f"/api/printers/{printerName}"
        try:
            resp = sendRequest("DELETE", endpoint=deleteUrl, context=context)
            if resp.status_code != 200:
                msg = f"Failed to delete printer {printerName}, status: {resp.status_code}"
                if continueOnError:
                    logger.warning(msg)
                else:
                    raise RuntimeError(msg)
            else:
                logger.info(f"Deleted printer {printerName}")
                context.deletedPrinterName = printerName
        except Exception as e:
            if continueOnError:
                logger.warning(f"Error deleting printer {printerName}: {e}")
            else:
                raise

    logger.info("All registered printers deleted")
    return True


# ---------------------------
# Parse JSON
# ---------------------------
def parseSafeResponse(response: requests.Response) -> list:
    try:
        data = response.json()
        if isinstance(data, dict):
            logger.info(f"Parsed response (dict):\n{json.dumps(data, indent=4)}")
            return [data]
        elif isinstance(data, list):
            logger.info(f"Parsed response (list):\n{json.dumps(data, indent=4)}")
            return data
        else:
            logger.info(f"Parsed response (other type):\n{data}")
            return [{"raw": str(data)}]
    except Exception:
        logger.info(f"Response could not be parsed as JSON, raw text:\n{response.text}")
        return [{"raw": response.text}]


    
# ---------------------------
# Schema and Required Keys Validation
# ---------------------------
def validateSchemaOrKeys(
    response, 
    requiredKeys: List[str] = None, 
    modelClass: Type[BaseModel] = None,
    allowExtraKeys: bool = True
):
    dataList = parseSafeResponse(response)

    if not dataList:
        raise RuntimeError("Response is empty, cannot validate")

    for i, item in enumerate(dataList):
        if requiredKeys:
            missing = [key for key in requiredKeys if key not in item]
            if missing:
                raise RuntimeError(f"Item {i} is missing required keys: {missing}")
            logger.info(f"Item {i} required keys validated: {requiredKeys}")

        # Schema validation with Pydantic
        if modelClass:
            try:
                obj = modelClass(**item)
            except ValidationError as e:
                logger.error(f"Item {i} failed schema validation: {e}")
                raise RuntimeError(f"Item {i} schema validation failed") from e
            else:
                logger.info(f"Item {i} successfully validated against {modelClass.__name__} schema")


            # Extra keys check
            if not allowExtraKeys:
                extraKeys = set(item.keys()) - set(obj.dict().keys())
                if extraKeys:
                    raise RuntimeError(f"Item {i} has extra keys: {extraKeys}")

    logger.info("All items in response validated successfully")
    return True




def assertAndLogStatusCode(context, expectedStatus):
    if not hasattr(context, "response") or context.response is None:
        raise RuntimeError("No response available in context to assert status code")

    actualStatus = context.response.status_code
    assert actualStatus == expectedStatus, f"Expected {expectedStatus}, got {actualStatus}"

    endpoint = getattr(context.response.request, 'url', None) or getattr(context.response, 'url', '<unknown>')
    
    from lib.logger import logger
    logger.info(f"Status code {expectedStatus} confirmed for endpoint: {endpoint}")
    
    
# ---------------------------
# List the registered printers as a list
# ---------------------------
import json

def logPrintersList(printers, title="printersList", newPrinterName=None, jsonPretty=False):
    logger.info(f"=== {title} ({len(printers)}) ===")
    
    header = f"{'Name':<35} {'Series':<15} {'Model':<15} {'Host/IP':<15} {'Status':<10} {'Timestamp':<25} {'Note'}"
    logger.info(header)
    logger.info("-" * len(header))
    
    for printer in printers:
        printerName = (printer.get("printerName") or printer.get("name") or "").strip()
        series = printer.get("series", "").strip()
        model = printer.get("model", "").strip()
        host = printer.get("hostNameOrIp", "").strip()
        status = printer.get("healthStatus", "").strip()
        timestamp = printer.get("healthStatusTimeStamp", "")
        
        marker = "<-- justPosted" if newPrinterName and printerName.lower() == newPrinterName.lower() else ""
        
        logger.info(
            f"{printerName:<35} {series:<15} {model:<15} {host:<15} {status:<10} {str(timestamp):<25} {marker}"
        )
    
    if jsonPretty:
        try:
            prettyJson = json.dumps(printers, indent=4, sort_keys=True, default=str)
            logger.info(f"Pretty JSON representation:\n{prettyJson}")
        except Exception as e:
            logger.error(f"Could not prettyPrint JSON: {e}")


def logPrintersListEski(printers, title="PrintersList", newPrinterName=None):
    logger.info(f"=== {title} ({len(printers)}) ===")
    
    header = f"{'Name':<35} {'Series':<15} {'Model':<15} {'Host/IP':<15} {'Note'}"
    logger.info(header)
    logger.info("-" * 95) 

    for printer in printers:
        printerName = (printer.get("printerName") or printer.get("name") or "").strip()
        series = printer.get("series", "").strip()
        model = printer.get("model", "").strip()
        host = printer.get("hostNameOrIp", "").strip()
        note = printer.get("note", "-").strip()

        marker = "<-- just posted" if newPrinterName and printerName.lower() == newPrinterName.lower() else ""
        logger.info(f"{printerName:<35} {series:<15} {model:<15} {host:<15} {note:<15} {marker}")


# ---------------------------
# Delete previous logs
# ---------------------------
def cleanOldLogs(maxAgeSeconds: int = None):
    cfg = config.loadConfig()
    maxAgeSeconds = maxAgeSeconds or cfg.get("logMaxAgeHours", 2) * 60 * 60
    logFolder = logger.logFolder

    if os.path.isdir(logFolder):
        now = time.time()
        for fileName in os.listdir(logFolder):
            filePath = os.path.join(logFolder, fileName)
            if not (os.path.isfile(filePath) and fileName.endswith(".log")):
                continue
            fileAge = now - os.path.getmtime(filePath)
            if fileAge > maxAgeSeconds:
                try:
                    os.remove(filePath)
                    logger.info(f"Deleted old log file: {fileName}")
                except Exception as e:
                    logger.warning(f"Failed to delete old log file {fileName}: {e}")
    else:
        logger.info(f"Log folder does not exist: {logFolder}")

    