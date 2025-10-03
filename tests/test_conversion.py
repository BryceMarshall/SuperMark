import unittest
from unittest.mock import MagicMock, patch
import json
import base64

from src.conversion import (
    BBox, 
    GridSpec, 
    RecogElement, 
    GridValue, 
    RecognizedText, 
    MarginGridNotebook,
    merge_md,
    margin_grid_spec
)
from src.markdown import MarkdownFile, MarkdownPage, MarkdownTitle, MarkdownLine


class TestBBox(unittest.TestCase):
    def test_init(self):
        """Test initializing a BBox"""
        bbox = BBox(10, 20, 30, 40)
        self.assertEqual(bbox.xmin, 10)
        self.assertEqual(bbox.xmax, 20)
        self.assertEqual(bbox.ymin, 30)
        self.assertEqual(bbox.ymax, 40)

    def test_within(self):
        """Test within method"""
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 25, 45)
        self.assertTrue(bbox1.within(bbox2))
        self.assertFalse(bbox2.within(bbox1))

    def test_contains(self):
        """Test contains method"""
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 25, 45)
        self.assertTrue(bbox2.contains(bbox1))
        self.assertFalse(bbox1.contains(bbox2))

    def test_overlaps_y(self):
        """Test overlaps_y method"""
        # Case 1: other.ymin <= self.ymin <= other.ymax
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 25, 35)
        self.assertTrue(bbox1.overlaps_y(bbox2))

        # Case 2: other.ymin <= self.ymax <= other.ymax
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 35, 45)
        self.assertTrue(bbox1.overlaps_y(bbox2))

        # Case 3: other.ymin <= self.ymin and other.ymax >= self.ymax
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 25, 45)
        self.assertTrue(bbox1.overlaps_y(bbox2))

        # Case 4: other.ymin >= self.ymin and other.ymax <= self.ymax
        bbox1 = BBox(10, 20, 25, 45)
        bbox2 = BBox(5, 25, 30, 40)
        self.assertTrue(bbox1.overlaps_y(bbox2))

        # Case 5: No overlap
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 50, 60)
        self.assertFalse(bbox1.overlaps_y(bbox2))

    def test_merge(self):
        """Test merge method"""
        bbox1 = BBox(10, 20, 30, 40)
        bbox2 = BBox(5, 25, 25, 45)
        merged = bbox1.merge(bbox2)
        self.assertEqual(merged.xmin, 5)
        self.assertEqual(merged.xmax, 25)
        self.assertEqual(merged.ymin, 25)
        self.assertEqual(merged.ymax, 45)

    def test_repr(self):
        """Test __repr__ method"""
        bbox = BBox(10, 20, 30, 40)
        self.assertEqual(repr(bbox), "(10, 20, 30, 40)")


class TestRecogElement(unittest.TestCase):
    def test_init_with_bbox(self):
        """Test initializing a RecogElement with a BBox"""
        bbox = BBox(10, 20, 30, 40)
        elem = RecogElement("test", bbox)
        self.assertEqual(elem.value, "test")
        self.assertEqual(elem.bbox, bbox)

    def test_init_without_bbox(self):
        """Test initializing a RecogElement without a BBox"""
        elem = RecogElement("test")
        self.assertEqual(elem.value, "test")
        self.assertIsInstance(elem.bbox, BBox)
        self.assertEqual(elem.bbox.xmin, 0)
        self.assertEqual(elem.bbox.xmax, 0)
        self.assertEqual(elem.bbox.ymin, 0)
        self.assertEqual(elem.bbox.ymax, 0)

    def test_from_json(self):
        """Test from_json method"""
        json_blob = {
            "label": "test",
            "bounding-box": {
                "x": 10,
                "y": 30,
                "width": 10,
                "height": 10
            }
        }
        elem = RecogElement.from_json(json_blob)
        self.assertEqual(elem.value, "test")
        self.assertEqual(elem.bbox.xmin, 10)
        self.assertEqual(elem.bbox.xmax, 20)  # x + width
        self.assertEqual(elem.bbox.ymin, 30)
        self.assertEqual(elem.bbox.ymax, 40)  # y + height

    def test_pixel_coordinates(self):
        """Test pixel_coordinates method"""
        bbox = BBox(10, 20, 30, 40)
        elem = RecogElement("test", bbox)

        # Test with page_width=1920, page_height=2560
        xmin, xmax, ymin, ymax = elem.pixel_coordinates(1920, 2560)

        # Expected values based on the scaling formula in the method
        expected_xmin = (10 / 162) * 1920
        expected_xmax = (20 / 162) * 1920
        expected_ymin = (30 / 216) * 2560
        expected_ymax = (40 / 216) * 2560

        self.assertEqual(xmin, expected_xmin)
        self.assertEqual(xmax, expected_xmax)
        self.assertEqual(ymin, expected_ymin)
        self.assertEqual(ymax, expected_ymax)

    def test_within(self):
        """Test within method"""
        elem_bbox = BBox(10, 20, 30, 40)
        elem = RecogElement("test", elem_bbox)

        # BBox that contains elem_bbox
        container_bbox = BBox(5, 25, 25, 45)

        self.assertTrue(elem.within(container_bbox))

        # BBox that doesn't contain elem_bbox
        non_container_bbox = BBox(15, 25, 35, 45)

        self.assertFalse(elem.within(non_container_bbox))

    def test_merge(self):
        """Test merge method"""
        bbox1 = BBox(10, 20, 30, 40)
        elem1 = RecogElement("test1", bbox1)

        bbox2 = BBox(5, 25, 25, 45)
        elem2 = RecogElement("test2", bbox2)

        merged = elem1.merge(elem2)

        self.assertEqual(merged.value, "test1test2")
        self.assertEqual(merged.bbox.xmin, 5)
        self.assertEqual(merged.bbox.xmax, 25)
        self.assertEqual(merged.bbox.ymin, 25)
        self.assertEqual(merged.bbox.ymax, 45)

        # Test with spacer
        merged_with_spacer = elem1.merge(elem2, " ")
        self.assertEqual(merged_with_spacer.value, "test1 test2")

    def test_repr(self):
        """Test __repr__ method"""
        bbox = BBox(10, 20, 30, 40)
        elem = RecogElement("test", bbox)
        self.assertEqual(repr(elem), "Value: test; (10, 20, 30, 40)")

    def test_str(self):
        """Test __str__ method"""
        elem = RecogElement("test")
        self.assertEqual(str(elem), "test")


class TestGridSpec(unittest.TestCase):
    def test_init(self):
        """Test initializing a GridSpec"""
        rows = 5
        cols = 5
        row_heights = [10, 20, 30, 40, 50]
        col_widths = [10, 20, 30, 40, 50]
        y_boundaries = [0, 10, 30, 60, 100, 150]
        x_boundaries = [0, 10, 30, 60, 100, 150]
        page_height = 150
        page_width = 150

        grid_spec = GridSpec(rows, cols, row_heights, col_widths, y_boundaries, x_boundaries, page_height, page_width)

        self.assertEqual(grid_spec.rows, rows)
        self.assertEqual(grid_spec.cols, cols)
        self.assertEqual(grid_spec.row_heights, row_heights)
        self.assertEqual(grid_spec.col_widths, col_widths)
        self.assertEqual(grid_spec.y_boundaries, y_boundaries)
        self.assertEqual(grid_spec.x_boundaries, x_boundaries)
        self.assertEqual(grid_spec.page_height, page_height)
        self.assertEqual(grid_spec.page_width, page_width)

    def test_pixel_to_grid(self):
        """Test pixel_to_grid method"""
        # Create a simple grid spec for testing
        grid_spec = GridSpec(
            rows=3, 
            cols=3, 
            row_heights=[10, 20, 30], 
            col_widths=[10, 20, 30], 
            y_boundaries=[0, 10, 30, 60], 
            x_boundaries=[0, 10, 30, 60], 
            page_height=60, 
            page_width=60
        )

        # Test various pixel coordinates
        # Point in first cell (0, 0)
        row, col = grid_spec.pixel_to_grid(5, 5)
        self.assertEqual(row, 0)
        self.assertEqual(col, 0)

        # Point in middle cell (1, 1)
        row, col = grid_spec.pixel_to_grid(20, 20)
        self.assertEqual(row, 1)
        self.assertEqual(col, 1)

        # Point in last cell (2, 2)
        row, col = grid_spec.pixel_to_grid(50, 50)
        self.assertEqual(row, 2)
        self.assertEqual(col, 2)

        # Point at boundary
        row, col = grid_spec.pixel_to_grid(10, 10)
        self.assertEqual(row, 1)
        self.assertEqual(col, 1)

        # Point outside grid (beyond max)
        row, col = grid_spec.pixel_to_grid(70, 70)
        self.assertEqual(row, 2)
        self.assertEqual(col, 2)

    def test_grid_to_class(self):
        """Test grid_to_class method"""
        # Use the margin_grid_spec from the module

        # Test title area
        self.assertEqual(margin_grid_spec.grid_to_class(0, 1), 'title')
        self.assertEqual(margin_grid_spec.grid_to_class(0, 19), 'title')

        # Test command area
        self.assertEqual(margin_grid_spec.grid_to_class(1, 0), 'command')
        self.assertEqual(margin_grid_spec.grid_to_class(27, 0), 'command')

        # Test content area
        self.assertEqual(margin_grid_spec.grid_to_class(1, 1), 'content')
        self.assertEqual(margin_grid_spec.grid_to_class(27, 20), 'content')

        # Test ignore area
        self.assertEqual(margin_grid_spec.grid_to_class(0, 0), 'ignore')
        self.assertEqual(margin_grid_spec.grid_to_class(28, 21), 'ignore')


class TestGridValue(unittest.TestCase):
    def test_init(self):
        """Test initializing a GridValue"""
        row = 1
        col = 2
        status = 'content'
        bbox = BBox(10, 20, 30, 40)
        elem = RecogElement("test", bbox)

        grid_value = GridValue(row, col, status, elem)

        self.assertEqual(grid_value.row, row)
        self.assertEqual(grid_value.col, col)
        self.assertEqual(grid_value.status, status)
        self.assertEqual(grid_value.elem, elem)
        self.assertEqual(grid_value.gridspec, margin_grid_spec)

    def test_from_recog_element(self):
        """Test from_recog_element method"""
        # Create a mock RecogElement that will return specific pixel coordinates
        elem = MagicMock()
        elem.pixel_coordinates.return_value = (500, 600, 500, 600)  # These should map to a specific grid cell

        # Create a mock GridSpec
        gridspec = MagicMock()
        gridspec.pixel_to_grid.return_value = (1, 2)  # Row 1, Col 2
        gridspec.grid_to_class.return_value = 'content'

        # Call the method
        grid_value = GridValue.from_recog_element(elem, gridspec)

        # Verify the results
        self.assertEqual(grid_value.row, 1)
        self.assertEqual(grid_value.col, 2)
        self.assertEqual(grid_value.status, 'content')
        self.assertEqual(grid_value.elem, elem)

        # Verify the method calls
        elem.pixel_coordinates.assert_called_once_with(gridspec.page_width, gridspec.page_height)
        gridspec.pixel_to_grid.assert_called_once_with(550, 550)  # Average of coordinates
        gridspec.grid_to_class.assert_called_once_with(1, 2)


class TestRecognizedText(unittest.TestCase):
    def test_init(self):
        """Test initializing a RecognizedText"""
        input_json = {"elements": [{"label": "test1"}, {"label": "test2"}]}
        recognized_text = RecognizedText(input_json)
        self.assertEqual(recognized_text.input_json, input_json)

    def test_get_labels(self):
        """Test get_labels method"""
        input_json = {
            "elements": [
                {"label": "test1"},
                {"type": "something", "label": "test2"},
                {"other": "no label"}
            ]
        }
        recognized_text = RecognizedText(input_json)
        labels = recognized_text.get_labels()
        self.assertEqual(labels, ["test1", "test2"])


class TestMarginGridNotebook(unittest.TestCase):
    def setUp(self):
        """Set up test fixtures"""
        # Create a mock Notebook
        self.notebook = MagicMock()
        self.notebook.pages = []

        # Create the MarginGridNotebook instance
        self.margin_notebook = MarginGridNotebook(self.notebook)

    @patch('src.conversion.RecogElement.from_json')
    @patch('src.conversion.GridValue.from_recog_element')
    def test_extract_grid_elements(self, mock_from_recog_element, mock_from_json):
        """Test _extract_grid_elements method"""
        # Create mock pages
        page1 = MagicMock()
        page1.get_recogn_text.return_value = base64.b64encode(json.dumps({
            "elements": [{"words": [{"bounding-box": {"x": 10, "y": 20, "width": 30, "height": 40}, "label": "test"}]}]
        }).encode('utf-8'))

        page2 = MagicMock()
        page2.get_recogn_text.return_value = None

        self.notebook.pages = [page1, page2]

        # Set up mocks
        mock_recog_element = MagicMock()
        mock_from_json.return_value = mock_recog_element

        mock_grid_value = MagicMock()
        mock_from_recog_element.return_value = mock_grid_value

        # Call the method
        result = self.margin_notebook._extract_grid_elements()

        # Verify results
        self.assertEqual(len(result), 1)  # Only one page should have elements
        self.assertEqual(result[0], [mock_grid_value])

        # Verify mock calls
        mock_from_json.assert_called_once()
        mock_from_recog_element.assert_called_once_with(mock_recog_element, margin_grid_spec)

    def test_group_grid_elements(self):
        """Test _group_grid_elements method"""
        # Create mock grid elements
        title_elem1 = MagicMock()
        title_elem1.status = 'title'
        title_elem1.elem.value = 'Title'
        title_elem1.elem.bbox.xmin = 10

        title_elem2 = MagicMock()
        title_elem2.status = 'title'
        title_elem2.elem.value = 'Page'
        title_elem2.elem.bbox.xmin = 20

        command_elem = MagicMock()
        command_elem.status = 'command'
        command_elem.elem.value = 'Command'
        command_elem.row = 1
        command_elem.elem.bbox.ymin = 100

        content_elem = MagicMock()
        content_elem.status = 'content'
        content_elem.value = 'Content'
        content_elem.row = 2

        # Create a page of grid elements
        page = [title_elem1, title_elem2, command_elem, content_elem]

        # Call the method
        result = self.margin_notebook._group_grid_elements([page])

        # Verify results
        self.assertIsInstance(result, MarkdownFile)
        self.assertEqual(len(result.pages), 1)

        md_page = result.pages[0]
        self.assertIsInstance(md_page, MarkdownPage)
        self.assertIsInstance(md_page.title, MarkdownTitle)
        self.assertEqual(len(md_page.lines), 1)


class TestMergeMd(unittest.TestCase):
    @patch('src.conversion.merge')
    def test_merge_md_new_file(self, mock_merge):
        """Test merge_md function when the markdown file doesn't exist"""
        # Set up mocks
        filepath = MagicMock()
        filepath.parts = ['root', 'sn', 'notebook.note']
        filepath.name = 'notebook.note'

        # Create mock paths
        md_path = MagicMock()
        md_path.exists.return_value = False

        archive_path = MagicMock()
        archive_path.exists.return_value = False

        # Mock the Path class and its methods
        with patch('src.conversion.Path') as mock_path:
            # Set up the Path constructor to return our filepath
            mock_path.return_value = filepath

            # Set up joinpath to return our mock paths
            filepath.joinpath.side_effect = lambda *args: md_path if 'md' in args else archive_path

            # Set up with_suffix to return the same mock path
            md_path.with_suffix.return_value = md_path
            archive_path.with_suffix.return_value = archive_path

            # Call the function
            merge_md("Test content", filepath)

            # Verify results
            archive_path.parent.mkdir.assert_called_once_with(parents=True, exist_ok=True)
            archive_path.write_text.assert_called_with("Test content", 'utf-8')

            md_path.parent.mkdir.assert_called_once_with(parents=True, exist_ok=True)
            md_path.write_text.assert_called_once()

            # Verify merge was not called
            mock_merge.assert_not_called()

    @patch('src.conversion.merge')
    def test_merge_md_existing_file(self, mock_merge):
        """Test merge_md function when the markdown file exists"""
        # Set up mocks
        filepath = MagicMock()
        filepath.parts = ['root', 'sn', 'notebook.note']
        filepath.name = 'notebook.note'

        # Create mock paths
        md_path = MagicMock()
        md_path.exists.return_value = True
        md_path.read_text.return_value = "---\ntitle: Test\n---\nExisting content"

        archive_path = MagicMock()
        archive_path.exists.return_value = True
        archive_path.read_text.return_value = "Old content"

        # Mock the merge function
        mock_merge.return_value = "Merged content"

        # Mock the Path class and its methods
        with patch('src.conversion.Path') as mock_path:
            # Set up the Path constructor to return our filepath
            mock_path.return_value = filepath

            # Set up joinpath to return our mock paths
            filepath.joinpath.side_effect = lambda *args: md_path if 'md' in args else archive_path

            # Set up with_suffix to return the same mock path
            md_path.with_suffix.return_value = md_path
            archive_path.with_suffix.return_value = archive_path

            # Call the function
            merge_md("New content", filepath)

            # Verify results
            archive_path.write_text.assert_called_with("New content", 'utf-8')

            # Verify merge was called with correct arguments
            mock_merge.assert_called_once_with("Existing content", "New content", "Old content")

            md_path.write_text.assert_called_once()


if __name__ == "__main__":
    unittest.main()
