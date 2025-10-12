from functools import reduce


class Frontmatter(dict):
    def __or__(self, other):
        for k, v in other.items():
            self[k] = v
        return self

    def __str__(self):
        frontmatter = "\n".join((f"{k}: {v}" for k, v in self.items()))
        return f'''---
{frontmatter}
---'''

class MarkdownLine:
    command_char_map = {
        "•" : "- [ ]",
        "●" : "- [ ]",
    }
    def __init__(self, command_char="-", words=[]):
        self.command_char = command_char
        self.words = [MarkdownElement(w) for w in words]

    def append(self, word):
        self.words.append(MarkdownElement(word))

    def __str__(self):
        starter = self.command_char
        if self.command_char in self.command_char_map:
            starter = self.command_char_map[self.command_char]

        content = ''
        if self.words:
            content += "".join([str(l) for l in self.words])

        return f"{starter}{content}"

class MarkdownElement(str):
    def __init__(self, element):
        super().__init__()
        self.element = element

    def __str__(self):
        if self.element in [".", ",", ":", "'", "\"", "?", "!"]:
            return str(self.element)
        else:
            return f" {self.element}"


class MarkdownTitle:
    def __init__(self, elements):
        self.elements = [MarkdownElement(e) for e in elements]

    def __str__(self):
        return "# " + " ".join(self.elements)

    def __radd__(self, other):
        return other + str(self)

class MarkdownPage:
    def __init__(self, title=MarkdownTitle(["Placeholder"]), frontmatter=None, lines=None):
        self.title = title
        self.frontmatter = Frontmatter()
        if frontmatter:
            self.frontmatter.update(frontmatter)

        self.lines = list()
        if lines:
            self.lines.extend(lines)

    def __str__(self):
        output = ""
        output += "\n" + self.title + "\n"
        for command in self.lines:
            output += "\n" + str(command)
        return output

class MarkdownFile:
    def __init__(self, pages=None):
        self.pages = pages or []
        self.frontmatter = Frontmatter()

    def add_page(self, page):
        self.pages.append(page)

    def build_frontmatter(self):
        fm = reduce(lambda acc, curr: acc | curr, [p.frontmatter for p in self.pages if p.frontmatter], self.frontmatter)
        return str(fm)

    def __str__(self):
        output = self.build_frontmatter()
        for page in self.pages:
            output += "\n" + str(page)
        return output
