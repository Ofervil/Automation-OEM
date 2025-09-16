# /api/printers -> printers list
PRINTER_KEYS = [
    "name",
    "printerSeries",
    "hostNameOrIp",
    "defaultPort",
    "printerModel",
    "connections"
]


# /api/printers/status -> printer statuses list
PRINTER_STATUS_KEYS = [
    "printerName",
    "connected",
    "healthStatus",
    "healthStatusTimeStamp"
]

# /api/printers/status -> health statuses
VALID_HEALTH_STATUSES = {"OPERATIONAL", "IDLE", "WARNING", "ERROR", "UNKNOWN"}


# /api/configuration ->  configuration settings
CONFIGURATION = [
    "projectName",
    "controllerName",
    "controllerIdentity",
    "initialisationTimeUtc",
    "language",
    "status",
    "enabledTimeUtc",
    "communicationPort",
    "databaseHost",
    "sqlInstance",
    "sqlPortNumber",
    "databaseName",
    "useServiceCredentials",
    "httpsEnabled"
]


# /api/status -> controller status 
CONTROLLER_STATUS = [
    "projectName",
    "status",
    "version"
]

# body in POST 
PRINTER_POSTBODY_KEYS = [
    "printerName", 
    "hostNameOrIp", 
    "series", 
    "model"
]