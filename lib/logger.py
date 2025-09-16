import logging
import os
import sys
import time
from lib import config

class Logger:
    def __init__(self):
        self.logFolder = os.path.join(config.PROJECT_ROOT, "testLogs")
        os.makedirs(self.logFolder, exist_ok=True)

        self.logLevelName = os.getenv("TEST_LOG_LEVEL", "INFO").upper()
        self.logLevel = getattr(logging, self.logLevelName, logging.INFO)

        self.testRunId = time.strftime("%Y-%m-%d_%H-%M-%S")

        self.logger = logging.getLogger("BehaveLogger")
        self.logger.setLevel(self.logLevel)
        self.logger.handlers.clear()

        # Console handler
        streamHandler = logging.StreamHandler(sys.stdout)
        streamHandler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        self.logger.addHandler(streamHandler)

        # File handler
        self.logFile = os.path.join(self.logFolder, f"TestRun_{self.testRunId}.log")
        fileHandler = logging.FileHandler(self.logFile, mode="w", encoding="utf-8")
        fileHandler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        self.logger.addHandler(fileHandler)

    def debug(self, msg): self.logger.debug(msg)
    def info(self, msg): self.logger.info(msg)
    def warning(self, msg): self.logger.warning(msg)
    def error(self, msg): self.logger.error(msg)
    def critical(self, msg): self.logger.critical(msg)


logger = Logger()
