import json

class SupernoteMetadata():
    def __init__(self, metadata_json):
        self.metadata = metadata_json
        self.file_id = self.metadata["__header__"]["FILE_ID"]
        self.device_series = self.metadata["__header__"]["APPLY_EQUIPMENT"][-1]

    # TODO: parse through metadata and return the relevant parts for titles, keyworks, links, stars, etc

    def titles(self):
        pass

    def keywords(self):
        pass

