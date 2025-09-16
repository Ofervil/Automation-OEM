import os
import json

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FOLDER = os.path.join(os.path.dirname(__file__), "../configFiles")
CONFIG_FILE = os.path.join(CONFIG_FOLDER, "config.json")
PRINTER_MODELS_FILE = os.path.join(CONFIG_FOLDER, "printerSeriesModels.json")


def loadConfig() -> dict:
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise Exception(f"Config file not found: {CONFIG_FILE}")
    except json.JSONDecodeError as e:
        raise Exception(f"Invalid JSON in {CONFIG_FILE}: {e}")


def getPrinterModels() -> list:
    try:
        with open(PRINTER_MODELS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("SupportedPrinters", [])
    except FileNotFoundError:
        raise Exception(f"Printer models file not found: {PRINTER_MODELS_FILE}")
    except json.JSONDecodeError as e:
        raise Exception(f"Invalid JSON in {PRINTER_MODELS_FILE}: {e}")
