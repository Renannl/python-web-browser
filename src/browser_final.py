import tkinter
import tkinter.font
import socket
import ssl

WIDTH, HEIGHT = 900, 700
HSTEP, VSTEP = 25, 30
SCROLL_STEP = 100
FONTS = {}

BLOCK_ELEMENTS = [
    "html", "body", "article", "section", "nav", "aside",
    "h1", "h2", "h3", "h4", "h5", "h6", "header",
    "footer", "p", "div"
]

class URL:
    def __init__(self, url):
        self.scheme, url = url.split("://", 1)
        if "/" not in url:
            url += "/"
        self.host, url = url.split("/", 1)
        self.path = "/" + url
        self.port = 443 if self.scheme == "https" else 80

    def request(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((self.host, self.port))

        if self.scheme == "https":
            ctx = ssl.create_default_context()
            s = ctx.wrap_socket(s, server_hostname=self.host)

        request = f"GET {self.path} HTTP/1.0\r\nHost: {self.host}\r\n\r\n"
        s.send(request.encode("utf8"))

        response = s.makefile("r", encoding="utf8", newline="\r\n")
        response.readline()

        while True:
            line = response.readline()
            if line == "\r\n":
                break

        content = response.read()
        s.close()
        return content

class Text:
    def __init__(self, text, parent):
        self.text = text
        self.parent = parent
        self.children = []

class Element:
    def __init__(self, tag, attributes, parent):
        self.tag = tag
        self.attributes = attributes
        self.parent = parent
        self.children = []

class HTMLParser:
    def __init__(self, body):
        self.body = body
        self.unfinished = []

    def parse(self):
        text = ""
        in_tag = False

        for c in self.body:
            if c == "<":
                in_tag = True
                if text.strip():
                    self.add_text(text)
                text = ""
            elif c == ">":
                in_tag = False
                self.add_tag(text.strip())
                text = ""
            else:
                text += c

        return self.finish()

    def add_text(self, text):
        parent = self.unfinished[-1]
        node = Text(text, parent)
        parent.children.append(node)

    def add_tag(self, tag):
        if not tag:
            return

        if tag.startswith("/"):
            node = self.unfinished.pop()
            if self.unfinished:
                self.unfinished[-1].children.append(node)
            return

        tag_name = tag.split()[0].lower()
        attrs = {}

        if "href=" in tag:
            start = tag.find("href=") + 5

            if tag[start] in ['"', "'"]:
                quote = tag[start]
                end = tag.find(quote, start + 1)
                href = tag[start + 1:end]
            else:
                end = tag.find(" ", start)
                if end == -1:
                    end = len(tag)
                href = tag[start:end]

            attrs["href"] = href

        parent = self.unfinished[-1] if self.unfinished else None
        node = Element(tag_name, attrs, parent)
        self.unfinished.append(node)

    def finish(self):
        while len(self.unfinished) > 1:
            node = self.unfinished.pop()
            self.unfinished[-1].children.append(node)
        return self.unfinished[0]

def get_font(size, weight, style):
    key = (size, weight, style)
    if key not in FONTS:
        font = tkinter.font.Font(
            family="Segoe UI",
            size=size,
            weight=weight,
            slant=style
        )
        FONTS[key] = font
    return FONTS[key]


class DocumentLayout:
    def __init__(self, node):
        self.node = node
        self.children = []

    def layout(self):
        self.width = 600
        self.x = (WIDTH - self.width) // 2
        self.y = VSTEP

        child = BlockLayout(self.node, self, None)
        self.children.append(child)
        child.layout()

    def paint(self):
        return []

class BlockLayout:
    def __init__(self, node, parent, previous):
        self.node = node
        self.parent = parent
        self.previous = previous
        self.children = []
        self.href = None

    def layout(self):
        self.x = self.parent.x
        self.width = self.parent.width

        self.y = self.parent.y if not self.previous else self.previous.y + self.previous.height

        if isinstance(self.node, Text) or self.node.tag not in BLOCK_ELEMENTS:
            self.layout_inline()
        else:
            prev = None
            for child in self.node.children:
                nxt = BlockLayout(child, self, prev)
                self.children.append(nxt)
                prev = nxt

            for child in self.children:
                child.layout()

            self.height = sum(c.height for c in self.children) if self.children else 0

    def layout_inline(self):
        self.cursor_x = 0
        self.cursor_y = 0
        self.size = 18
        self.weight = "normal"
        self.style = "roman"
        self.line = []
        self.display_list = []

        self.recurse(self.node)
        self.flush()

        self.height = self.cursor_y

    def recurse(self, node):
        if isinstance(node, Text):
            for word in node.text.split():
                self.word(word)
        else:
            if node.tag == "a":
                self.href = node.attributes.get("href")

            elif node.tag == "h1":
                self.size = 32
                self.weight = "bold"
                self.flush()

            elif node.tag == "h2":
                self.size = 26
                self.weight = "bold"
                self.flush()

            for child in node.children:
                self.recurse(child)

            if node.tag == "a":
                self.href = None

            elif node.tag in ["h1", "h2"]:
                self.size = 18
                self.weight = "normal"
                self.flush()

    def word(self, word):
        font = get_font(self.size, self.weight, self.style)
        w = font.measure(word)

        if self.cursor_x + w > self.width:
            self.flush()

        self.line.append((self.cursor_x, word, font, self.href))
        self.cursor_x += w + font.measure(" ")

    def flush(self):
        if not self.line:
            return

        metrics = [font.metrics() for _, _, font, _ in self.line]
        max_ascent = max(m["ascent"] for m in metrics)
        baseline = self.cursor_y + 1.2 * max_ascent

        for rel_x, word, font, href in self.line:
            x = self.x + rel_x
            y = self.y + baseline - font.metrics("ascent")
            self.display_list.append((x, y, word, font, href))

        max_descent = max(m["descent"] for m in metrics)
        self.cursor_y = baseline + 1.2 * max_descent
        self.cursor_x = 0
        self.line = []

    def paint(self):
        cmds = []
        if hasattr(self, "display_list"):
            for x, y, word, font, href in self.display_list:
                cmds.append(DrawText(x, y, word, font, href))
        return cmds

class DrawText:
    def __init__(self, x, y, text, font, href):
        self.left = x
        self.top = y
        self.text = text
        self.font = font
        self.href = href
        self.bottom = y + font.metrics("linespace")

    def execute(self, scroll, canvas, hovered):
        is_hover = (self == hovered)

        if self.href:
            color = "#1a0dab"
        else:
            color = "#202124"

        if is_hover:
            color = "#d93025"

        if self.href:
            font = tkinter.font.Font(
                family=self.font.actual("family"),
                size=self.font.actual("size"),
                weight=self.font.actual("weight"),
                slant=self.font.actual("slant"),
                underline=1
            )
        else:
            font = self.font

        canvas.create_text(
            self.left,
            self.top - scroll,
            text=self.text,
            font=font,
            fill=color,
            anchor='nw'
        )

def paint_tree(layout, display_list):
    display_list.extend(layout.paint())
    for child in getattr(layout, "children", []):
        paint_tree(child, display_list)

class Browser:
    def __init__(self):
        self.window = tkinter.Tk()

        self.top = tkinter.Frame(self.window)
        self.top.pack(fill="x")

        self.entry = tkinter.Entry(self.top)
        self.entry.pack(fill="x", padx=5, pady=5)
        self.entry.bind("<Return>", self.load_url)

        self.canvas = tkinter.Canvas(
            self.window,
            width=WIDTH,
            height=HEIGHT,
            bg="#f5f5f5"
        )
        self.canvas.pack()

        self.scroll = 0
        self.hovered = None

        self.window.bind("<Down>", self.scroll_down)
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<Motion>", self.mouse_move)

    def mouse_move(self, e):
        y = e.y + self.scroll
        self.hovered = None

        for cmd in self.display_list:
            if not isinstance(cmd, DrawText):
                continue

            if cmd.href:
                if cmd.left <= e.x <= cmd.left + cmd.font.measure(cmd.text):
                    if cmd.top <= y <= cmd.bottom:
                        self.hovered = cmd
                        break

        if self.hovered:
            self.canvas.config(cursor="hand2")
        else:
            self.canvas.config(cursor="")

        self.draw()

    def load_url(self, e=None):
        url = self.entry.get()
        if "://" not in url:
            url = "http://" + url
        self.load(URL(url))

    def load(self, url):
        self.entry.delete(0, tkinter.END)
        self.entry.insert(0, f"{url.scheme}://{url.host}{url.path}")

        body = url.request()
        root = HTMLParser(body).parse()

        self.document = DocumentLayout(root)
        self.document.layout()

        self.display_list = []
        paint_tree(self.document, self.display_list)

        self.draw()

    def draw(self):
        self.canvas.delete("all")

        for cmd in self.display_list:
            if cmd.top > self.scroll + HEIGHT:
                continue
            if cmd.bottom < self.scroll:
                continue
            cmd.execute(self.scroll, self.canvas, self.hovered)

    def scroll_down(self, e):
        self.scroll += SCROLL_STEP
        self.draw()

    def click(self, e):
        y = e.y + self.scroll

        for cmd in self.display_list:
            if not isinstance(cmd, DrawText):
                continue

            if cmd.left <= e.x <= cmd.left + cmd.font.measure(cmd.text):
                if cmd.top <= y <= cmd.bottom:
                    if cmd.href:
                        url = cmd.href

                        if "://" not in url:
                            base = self.entry.get()
                            if not base.endswith("/"):
                                base += "/"
                            url = base + url.lstrip("/")

                        self.load(URL(url))
                        return

if __name__ == "__main__":
    import sys
    Browser().load(URL(sys.argv[1]))
    tkinter.mainloop()

