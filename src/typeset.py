from PIL import Image, ImageDraw, ImageFont
import textwrap

class ImageController:
    def __init__(self):
        self.img = Image.new("L", (1920, 2650), 255)
        self.draw = ImageDraw.Draw(self.img)
        self.font = ImageFont.load_default(size=40)

    def with_background(self, ):
        self.draw.line([(160, 0), (160, 2560)], fill=160, width=5)
        self.draw.line([(0, 160), (1920, 160)], fill=160, width=5)
        for j in range(80, 2560, 80):
            for i in range(80, 1920, 80):
                self.draw.circle(
                    (i, j),
                    3,
                    fill=130
                )

    def draw_title(self, title="Supernote"):
        xoffset, yoffset = 30, -5
        titlehome = (160 + xoffset, 160 + yoffset)

        self.draw.text(titlehome, title, spacing=100, font_size=60, anchor="lb")

    def wrap_text(self, text: str, line_length: int):
        lines = ['']
        for word in text.split():
            line = f'{lines[-1]} {word}'.strip()
            print(line)
            print(self.font.getlength(line))
            if self.font.getlength(line) <= line_length:
                lines[-1] = line
            else:
                lines.append(word)
        return lines

    def draw_leader(self, leader, coordinate):
        x, y = coordinate
        xoffset, yoffset = 40, -40
        contentcoord = ((x * 80) + xoffset, (y * 80) + yoffset)
        self.draw.text(contentcoord, leader, "black", font=self.font, font_size=80, stroke_width=2, anchor="mm")

    def draw_content(self, content, coordinate):
        x, y = coordinate
        xoffset, yoffset = 40, -40
        contentcoord = ((x * 80) + xoffset, (y * 80) + yoffset)

        lines = self.wrap_text(content, 1920 - (80*3))
        for line in lines:
            self.draw.text(contentcoord, line, "black", font=self.font, anchor="lm")
            contentcoord = (contentcoord[0], contentcoord[1] + 80)

        # bbox = self.draw.textbbox(
        #     contentcoord,
        #     content,
        #     font=self.font,
        #     anchor="lm")
        #




    def save(self, filename):
        self.img.save(filename)



if __name__ == "__main__":
    ic = ImageController()
    ic.with_background()
    ic.draw_title()
    ic.draw_content("test", (2, 5))
    ic.draw_leader("--", (1, 5))
    ic.draw_content(" www www "*20, (2, 8))
    ic.draw_leader("--", (1, 8))
    ic.draw_content("Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet Lorem Ipsum Dolor Amet", (2, 11))
    ic.save("test.png")
    # img = Image.new("L", (1920, 2650), 255)
    # draw = ImageDraw.Draw(img)
    # font = ImageFont.load_default(size=40)
    # font.size = 64
    # with open("/Users/bryce/Obsidian/Supernote/md/Note/grocery.md", "r") as f:
    #     draw.textbbox((50, 50), "test this here", font_size=100)
    #     draw.text((50, 50), f.read(), (0, 0, 0), font=font)
    # img.save("80x80Grid.png")