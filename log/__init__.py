import logging

class FsFilter(logging.Filter):
    def filter(self, record):
        # Example: Only log messages that contain a specific keyword
        if "fsevents" in record.getMessage():
            return False
        return True

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

handler = logging.StreamHandler()
handler.setLevel(logging.DEBUG)
handler.addFilter(FsFilter())

logger.addHandler(handler)
