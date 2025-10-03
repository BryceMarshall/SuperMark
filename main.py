import sys
import logging

from watchdog.observers import Observer
# import supernotelib as sn
from supernotelib import Notebook

from src.conversion import RecognizedText, bytes_to_json
from log import logger
from src.event_handlers import NoteEventHandler

#
# def summarize(notebook : Notebook):
#     print(f"Notebook signature: {notebook.get_signature()}")
#     print(f"Notebook ID: {notebook.get_fileid()}")
#     print(f"Titles: {len(notebook.titles)}")
#     for title in notebook.titles:
#         pass
#         # b64 = base64.b64decode(title.content[1:])
#         # print(b64)
#         # text = b64.decode('utf-8')
#         # print(f"{text} on page {title.page_number} at position {title.position} with metadata {title.metadata}")
#     print(f"Links: {len(notebook.links)}")
#     for link in notebook.links:
#         print(f"{link.content} on page {link.page_number} at position {link.position} with metadata {link.metadata}")
#     print(f"Pages: {len(notebook.pages)}")
#     for page in notebook.pages:
#         print(f"{page.content} {page.get_style()} {page.metadata}")
#         if page.recogn_text:
#             print("Recognized text")
#             rt = RecognizedText(bytes_to_json(page.recogn_text))
#             print(rt.get_labels())
#     print(f"Cover: {notebook.cover}")
#     print(f"metadata: {notebook.metadata}")


def main():
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s - %(message)s',
                        datefmt='%Y-%m-%d %H:%M:%S')
    path = sys.argv[1] if len(sys.argv) > 1 else '/Users/bryce/Obsidian/Supernote/sn/Note'
    observer = Observer()
    observer.schedule(NoteEventHandler(), path, recursive=True)
    observer.start()
    try:
        logger.debug("Starting watchdog loop")
        while observer.is_alive():
            observer.join(1)
    except Exception as e:
        print(f"Exception: {e}")
    finally:
        observer.stop()
        observer.join()

if __name__ == "__main__":
    logger.debug("Starting main")
    main()

