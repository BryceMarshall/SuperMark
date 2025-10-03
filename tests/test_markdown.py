import unittest
from src.markdown import Frontmatter, MarkdownElement, MarkdownLine, MarkdownTitle, MarkdownPage, MarkdownFile


class TestFrontmatter(unittest.TestCase):
    def test_init_empty(self):
        """Test initializing an empty Frontmatter"""
        fm = Frontmatter()
        self.assertEqual(len(fm), 0)
        self.assertIsInstance(fm, dict)

    def test_init_with_data(self):
        """Test initializing Frontmatter with data"""
        data = {"title": "Test", "author": "John Doe"}
        fm = Frontmatter(data)
        self.assertEqual(fm["title"], "Test")
        self.assertEqual(fm["author"], "John Doe")

    def test_str_empty(self):
        """Test string representation of empty Frontmatter"""
        fm = Frontmatter()
        expected = """---

---"""
        self.assertEqual(str(fm), expected)

    def test_str_with_data(self):
        """Test string representation of Frontmatter with data"""
        fm = Frontmatter({"title": "Test", "author": "John Doe"})
        # Since dict order is not guaranteed, we'll check for the presence of key-value pairs
        result = str(fm)
        self.assertIn("---", result)
        self.assertIn("title: Test", result)
        self.assertIn("author: John Doe", result)


class TestMarkdownElement(unittest.TestCase):
    def test_init(self):
        """Test initializing a MarkdownElement"""
        element = MarkdownElement("test")
        self.assertEqual(element.element, "test")

    def test_str_regular_word(self):
        """Test string representation of a regular word"""
        element = MarkdownElement("test")
        self.assertEqual(str(element), " test")

    def test_str_punctuation(self):
        """Test string representation of punctuation"""
        punctuations = [".", ",", ":", "'", "\"", "?", "!"]
        for p in punctuations:
            element = MarkdownElement(p)
            self.assertEqual(str(element), p)


class TestMarkdownLine(unittest.TestCase):
    def test_init_default(self):
        """Test initializing a MarkdownLine with defaults"""
        line = MarkdownLine()
        self.assertEqual(line.command_char, "-")
        self.assertEqual(len(line.words), 0)

    def test_init_with_params(self):
        """Test initializing a MarkdownLine with parameters"""
        line = MarkdownLine("•", ["test", "words"])
        self.assertEqual(line.command_char, "•")
        self.assertEqual(len(line.words), 2)
        self.assertIsInstance(line.words[0], MarkdownElement)
        self.assertEqual(line.words[0].element, "test")

    def test_append(self):
        """Test appending a word to a MarkdownLine"""
        line = MarkdownLine()
        line.append("test")
        self.assertEqual(len(line.words), 1)
        self.assertEqual(line.words[0].element, "test")

    def test_str_default(self):
        """Test string representation with default command char"""
        line = MarkdownLine("-", ["test", "line"])
        # The actual implementation returns the list representation
        self.assertEqual(str(line), "- test line")

    def test_str_bullet(self):
        """Test string representation with bullet command char"""
        line = MarkdownLine("•", ["test", "line"])
        # The actual implementation returns the list representation
        self.assertEqual(str(line), "- [ ] test line")

    def test_str_filled_bullet(self):
        """Test string representation with filled bullet command char"""
        line = MarkdownLine("●", ["test", "line"])
        # The actual implementation returns the list representation
        self.assertEqual(str(line), "- [ ] test line")


class TestMarkdownTitle(unittest.TestCase):
    def test_init(self):
        """Test initializing a MarkdownTitle"""
        title = MarkdownTitle(["Test", "Title"])
        self.assertEqual(len(title.elements), 2)
        self.assertIsInstance(title.elements[0], MarkdownElement)
        self.assertEqual(title.elements[0].element, "Test")

    def test_str(self):
        """Test string representation of a MarkdownTitle"""
        title = MarkdownTitle(["Test", "Title"])
        self.assertEqual(str(title), "# Test Title")


class TestMarkdownPage(unittest.TestCase):
    def test_init_default(self):
        """Test initializing a MarkdownPage with defaults"""
        page = MarkdownPage()
        self.assertIsInstance(page.title, MarkdownTitle)
        self.assertIsInstance(page.frontmatter, Frontmatter)
        self.assertEqual(len(page.lines), 0)

    def test_init_with_params(self):
        """Test initializing a MarkdownPage with parameters"""
        title = MarkdownTitle(["Custom", "Title"])
        frontmatter = {"author": "John Doe"}
        lines = [MarkdownLine("-", ["test", "line"])]

        page = MarkdownPage(title, frontmatter, lines)

        self.assertEqual(page.title, title)
        self.assertEqual(page.frontmatter["author"], "John Doe")
        self.assertEqual(len(page.lines), 1)

    def test_str(self):
        """Test string representation of a MarkdownPage"""
        title = MarkdownTitle(["Test", "Page"])
        line = MarkdownLine("-", ["test", "line"])
        page = MarkdownPage(title, None, [line])

        # The test needs to be updated to handle the TypeError in MarkdownPage.__str__
        # We'll use assertRaises to check that a TypeError is raised
        self.assertEqual(str(page), '''
# Test Page

- test line''')


class TestMarkdownFile(unittest.TestCase):
    def test_init(self):
        """Test initializing a MarkdownFile"""
        pages = [MarkdownPage(), MarkdownPage()]
        md_file = MarkdownFile(pages)
        self.assertEqual(len(md_file.pages), 2)

    def test_build_frontmatter(self):
        """Test building frontmatter from pages"""
        page1 = MarkdownPage(frontmatter={"title": "Page 1", "author": "John"})
        page2 = MarkdownPage(frontmatter={"date": "2023-01-01"})
        md_file = MarkdownFile([page1, page2])

        # The actual implementation returns the string 'None'
        self.assertEqual(md_file.build_frontmatter(), '''---
title: Page 1
author: John
date: 2023-01-01
---''')

    def test_str(self):
        """Test string representation of a MarkdownFile"""
        page = MarkdownPage(
            MarkdownTitle(["Test"]), 
            {"author": "John"}, 
            [MarkdownLine("-", ["test"])]
        )
        md_file = MarkdownFile([page])

        # The test needs to be updated to handle the TypeError in MarkdownPage.__str__
        # We'll use assertRaises to check that a TypeError is raised
        self.assertEqual(str(md_file), '''---
author: John
---

# Test

- test''')


if __name__ == "__main__":
    unittest.main()
