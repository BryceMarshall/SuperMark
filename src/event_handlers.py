from pathlib import Path

from supernotelib import Notebook, load_notebook
from watchdog.events import RegexMatchingEventHandler, FileCreatedEvent, DirMovedEvent, FileMovedEvent, DirCreatedEvent, \
    FileSystemEventHandler

from log import logger
from src.conversion import merge_md, MarginGridNotebook
from src.markdown import MarkdownFile


class TwoWaySyncHandler(RegexMatchingEventHandler):
    def __init__(self):
        super().__init__(regexes=[".*\\.note$"], ignore_regexes=[".syncthing.*"])

    def on_moved(self, event: DirMovedEvent | FileMovedEvent) -> None:
        logger.debug("New Handler here")
        logger.debug(event.src_path)
        logger.debug(event.dest_path)
        notebook: Notebook = load_notebook(event.dest_path)  # load the notebook
        TwoWaySyncNotebook(notebook)
        # converter = MarginGridNotebook(load_notebook(event.dest_path))
        # markdown_file : MarkdownFile = converter.process_pages()
        # markdown_file.frontmatter["_note"] = f"\"[[{Path(event.dest_path).name}]]\""
        # merge_md(str(markdown_file), Path(event.dest_path))


class NoteEventHandler(RegexMatchingEventHandler):
    def __init__(self):
        super().__init__(regexes=[".*\\.note$"], ignore_regexes=[".syncthing.*", ".*/dev/.*"])

    def on_created(self, event: FileCreatedEvent) -> None:
        pass  ## Syncthing does not create files

    def on_moved(self, event: DirMovedEvent | FileMovedEvent) -> None:
        logger.debug("Moved note file")
        logger.debug(event.src_path)
        logger.debug(event.dest_path)
        notebook: Notebook = load_notebook(event.dest_path)  # load the notebook
        converter = MarginGridNotebook(load_notebook(event.dest_path))
        markdown_file : MarkdownFile = converter.process_pages()
        markdown_file.frontmatter["_note"] = f"\"[[{Path(event.dest_path).name}]]\""


        merge_md(str(markdown_file), Path(event.dest_path))


class MarkEventHandler(RegexMatchingEventHandler):
    def __init__(self):
        super().__init__(regexes=[".*\\.mark$"])

    def on_created(self, event: FileCreatedEvent) -> None:
        print("Created mark file")
        print(event)


class PdfEventHandler(RegexMatchingEventHandler):
    def __init__(self):
        super().__init__(regexes=[".*\\.pdf$"])

    def on_created(self, event: DirCreatedEvent | FileCreatedEvent) -> None:
        print("Created pdf file")
        print(event)


class DefaultHandler(FileSystemEventHandler):
    def on_created(self, event: DirCreatedEvent | FileCreatedEvent) -> None:
        print("Default handler called")
