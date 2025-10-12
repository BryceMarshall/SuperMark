import base64
import json
import math
import re
from collections import defaultdict
from functools import reduce
from pathlib import Path

import numpy as np
from more_itertools import partition
from supernotelib.decoder import RattaRleX2Decoder
from three_merge import merge

from log import logger
from supernotelib import Page, Notebook

from src.markdown import MarkdownFile, MarkdownTitle, MarkdownLine, MarkdownPage

class TwoWaySyncNotebook:
    def __init__(self, notebook: Notebook):
        self.notebook = notebook

class MarginGridNotebook:
    def __init__(self, notebook: Notebook):
        self.notebook = notebook

    def process_pages(self):
        pages_of_grid_elements = self._extract_grid_elements()
        markdown_file : MarkdownFile =  self._group_grid_elements(pages_of_grid_elements)
        return markdown_file

    def _group_grid_elements(self, pages_of_grid_elements):
        page_text = []
        md_file = MarkdownFile()

        for i, page in enumerate(pages_of_grid_elements):
            bitmap, size, bpp = RattaRleX2Decoder().decode(self.notebook.pages[i].layers[0].get_content(), self.notebook.page_width,
                                                           self.notebook.page_height)
            md_page = MarkdownPage()

            ## Handle title
            title_elements = [t for t in page if t.status == 'title']
            title_elements = sorted(title_elements, key=lambda t: t.elem.bbox.xmin)
            title = MarkdownTitle([t.elem.value for t in title_elements])
            md_page.title = title


            command_elements = [c for c in page if c.status == 'command']
            command_elements = sorted(command_elements, key=lambda c: c.elem.bbox.ymin)

            command_cells = self.identify_command_cells(bitmap)
            # Match command elements with cells
            for cell in command_cells:
                matching = [c for c in command_elements if c.row == cell]
                if len(matching) == 0:
                    command_elements.append(GridValue(cell, 0, 'command', RecogElement("-")))
                if len(matching) >= 1:
                    continue

            command_elements = sorted(command_elements, key=lambda c: c.row)

            content_elements = [c for c in page if c not in title_elements and c not in command_elements]
            content_elements = sorted(content_elements, key=lambda c: (c.row, c.col))

            cmd_dict = defaultdict(list)
            for j in range(0, len(command_elements)):
                current = command_elements[j]
                next = command_elements[j + 1] if j < len(command_elements) - 1 else None
                if next is None:
                    cmd_dict[current] = content_elements
                    break

                while True and content_elements:
                    next_content = content_elements.pop(0)
                    if next_content.row >= next.row:
                        content_elements.insert(0, next_content)
                        break
                    else:
                        cmd_dict[current].append(next_content)

            md_lines = [MarkdownLine(k.elem.value, [vs.elem.value for vs in v]) for k,v in cmd_dict.items()]
            md_page.lines = md_lines
            md_file.add_page(md_page)

        return md_file

    def identify_command_cells(self, bitmap):
        arr = np.frombuffer(bitmap, dtype="u1").reshape((2560, 1920))
        command_pixels = arr[:, :230]
        separated_rows = [
            command_pixels[y_start:y_end, :]  # Isolate each block of rows within boundaries
            for y_start, y_end in zip(y_boundaries[:-1], y_boundaries[1:])
        ]
        return [i for i, cell in enumerate(separated_rows) if len(np.unique(cell)) != 1]

    def _extract_grid_elements(self):
        pages = []
        for page in self.notebook.pages:
            # bitmap, size, bpp = RattaRleX2Decoder().decode(page.layers[0].get_content(), self.notebook.page_width,
            #                                            self.notebook.page_height)

            if page.get_recogn_text() is None:
                continue
            recognized_json = json.loads(base64.b64decode(page.get_recogn_text()).decode('utf-8'))
            elements = recognized_json["elements"]
            elems = [element['words'] for element in elements if "words" in element]
            flattened = sum(elems, [])

            recog_elements = [RecogElement.from_json(elem) for elem in flattened if "bounding-box" in elem]
            grid_elements = [GridValue.from_recog_element(elem, margin_grid_spec) for elem in recog_elements]

            pages.append(grid_elements)
        return pages


class BBox():
    def __init__(self, xmin, xmax, ymin, ymax):
        self.xmin = xmin
        self.xmax = xmax
        self.ymin = ymin
        self.ymax = ymax

    def within(self, other):
        return self.xmin > other.xmin and \
               self.ymin > other.ymin and \
               self.xmax < other.xmax and \
               self.ymax < other.ymax

    def contains(self, other):
        return other.within(self)

    def overlaps_y(self, other):
        # return true if the bboxes of either element encompass the same y-value
        return (other.ymin <= self.ymin <= other.ymax) or \
               (other.ymin <= self.ymax <= other.ymax ) or \
               (other.ymin <= self.ymin and other.ymax >= self.ymax) or \
               (other.ymin >= self.ymin and other.ymax <= self.ymax)

    def merge(self, other):
        return BBox(
            min(self.xmin, other.xmin),
            max(self.xmax, other.xmax),
            min(self.ymin, other.ymin),
            max(self.ymax, other.ymax)
        )

    def __repr__(self):
        return f"({self.xmin}, {self.xmax}, {self.ymin}, {self.ymax})"



class GridSpec:
    def __init__(self, rows, cols, row_heights, col_widths, y_boundaries, x_boundaries, page_height, page_width):
        self.rows = rows
        self.cols = cols
        self.row_heights = row_heights
        self.col_widths = col_widths
        self.y_boundaries = y_boundaries
        self.x_boundaries = x_boundaries
        self.page_height = page_height
        self.page_width = page_width


    def bbox_to_pixel(self, bbox):
        max_x = 162.24  # Maximum coordinate for x in transcription data
        max_y = 216.32  # Maximum coordinate for y in transcription data

        # Scale x and width to match the notebook's page width
        scaled_xmin = (bbox.xmin / max_x) * self.page_width
        import pdb; pdb.set_trace()
        scaled_xmax = (bbox.xmax / max_x) * self.page_width

        # Scale y and height to match the notebook's page height
        scaled_ymin = (bbox.ymin / max_y) * self.page_height
        scaled_ymax = (bbox.ymax / max_y) * self.page_height

        return scaled_xmin, scaled_xmax, scaled_ymin, scaled_ymax

    def pixel_to_grid(self, x, y):
        # Find which grid cell this belongs to
        try:
            row = next(r for r in range(len(self.row_heights))
                   if y < self.y_boundaries[r + 1])
        except StopIteration:
            row = len(self.row_heights) - 1

        try:
            col = next(c for c in range(len(self.col_widths))
                       if x < self.x_boundaries[c + 1])
        except StopIteration:
            col = len(self.col_widths) - 1
        return row, col

    def grid_to_class(self, row, col):
        if row == 0 and 1 <= col <= 19:
            return 'title'
        elif 1 <= row <= 27 and col == 0:
            return 'command'
        elif 1 <= row <= 27 and 1 <= col <= 20:
            return 'content'
        return 'ignore'

y_boundaries = [0, 175, 261, 347, 433, 519, 605, 691, 777, 863, 949, 1035, 1121, 1207, 1293, 1379, 1465, 1551, 1637, 1723, 1809, 1895, 1981, 2067, 2153, 2239, 2325, 2411, 2560]
x_boundaries = [0, 230, 316, 402, 488, 574, 660, 746, 832, 918, 1004, 1090, 1176, 1262, 1348, 1434, 1520, 1606, 1692, 1778, 1920]
row_heights = [230] + ([86] * 18) + [142]
col_widths = [175] + ([86] * 26) + [149]
page_height = 2560
page_width = 1920
margin_grid_spec = GridSpec(29, 21, row_heights, col_widths, y_boundaries, x_boundaries, page_height, page_width)


class RecogElement:
    def __init__(self, value, bbox: BBox = None):
        self.value = value
        self.bbox = bbox if bbox is not None else BBox(0, 0, 0, 0)

    @classmethod
    def from_json(cls, json_blob):
        bbox = json_blob['bounding-box']
        bbox = BBox(bbox['x'], bbox['x'] + bbox['width'], bbox['y'], bbox['y'] + bbox['height'])
        value = json_blob['label']

        return cls(value, bbox)

    def pixel_coordinates(self, page_width, page_height):
            max_x = 162  # Maximum coordinate for x in transcription data
            max_y = 216  # Maximum coordinate for y in transcription data

            # Scale x and width to match the notebook's page width
            scaled_xmin = (self.bbox.xmin / max_x) * page_width
            scaled_xmax = (self.bbox.xmax / max_x) * page_width

            # Scale y and height to match the notebook's page height
            scaled_ymin = (self.bbox.ymin / max_y) * page_height
            scaled_ymax = (self.bbox.ymax / max_y) * page_height

            return scaled_xmin, scaled_xmax, scaled_ymin, scaled_ymax

    def within(self, bbox: BBox) -> bool:
        return self.bbox.within(bbox)

    def merge(self, other, spacer=""):
        return RecogElement(
            self.value + spacer + other.value,
            self.bbox.merge(other.bbox)
        )

    def __repr__(self):
        return f"Value: {self.value}; {self.bbox}"

    def __str__(self):
        return self.value


class GridValue:
    def __init__(self, row, col, status, elem: RecogElement = None):
        self.gridspec = margin_grid_spec
        self.row = row
        self.col = col
        self.status = status
        self.elem = elem

    @classmethod
    def from_recog_element(cls, elem: RecogElement, gridspec: GridSpec):
        xmin, xmax, ymin, ymax = elem.pixel_coordinates(gridspec.page_width, gridspec.page_height)
        row, col = gridspec.pixel_to_grid(sum([xmin, xmax])/2, sum([ymin, ymax])/2)
        status = gridspec.grid_to_class(row, col)
        return cls(row, col, status, elem)


class RecognizedText:
    def __init__(self, input_json):
        self.input_json = input_json

    def get_labels(self):
        elems = [e for e in self.input_json["elements"] if "label" in e]
        return [e["label"] for e in elems]


def merge_md(text, filepath):
    index = filepath.parts.index('sn')

    md_path = Path(*filepath.parts[:index]).joinpath(*["md", *filepath.parts[index + 1:]]).with_suffix(".md")
    archive_path = Path(*filepath.parts[:index]).joinpath(*[".archive", *filepath.parts[index + 1:]]).with_suffix(".md")

    if not archive_path.exists():
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_text(text, 'utf-8')

    if md_path.exists():
        md_text = md_path.read_text('utf-8')

        archive_text = archive_path.read_text('utf-8')
        logger.debug(f"Recog text: {text}")
        logger.debug(f"MD text: {md_text}")
        logger.debug(f"Last recognized text: {archive_text}")
        to_write = merge(md_text, text, archive_text)
        logger.debug(f"Conducted merge: {to_write}")
    else:
        logger.debug(f"No md file found, writing: {text}")
        to_write = text

    logger.debug("Merge completed")
    archive_path.write_text(text, 'utf-8')

    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(to_write, 'utf-8')

