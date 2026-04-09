import tkinter
import tkinter.font
import socket
import ssl

WIDTH, HEIGHT = 800, 600
HSTEP, VSTEP = 13, 18
SCROLL_STEP = 100
FONTS = {}

class URL:
    def __init__(self, url):
        self.scheme, url = url.split("://", 1)
        if "/" not in url:
            url += "/"
        self.host, url = url.split("/", 1)
        self.path = "/" + url
        self.port = 443 if self.scheme == "https" else 80

    def request(self):
        s = socket.socket()
        s.connect((self.host, self.port))

        if self.scheme == "https":
            ctx = ssl.create_default_context()
            s = ctx.wrap_socket(s, server_hostname=self.host)

        req = f"GET {self.path} HTTP/1.0\r\nHost: {self.host}\r\n\r\n"
        s.send(req.encode())

        response = s.makefile("r", encoding="utf8", newline="\r\n")
        response.readline()

        while True:
            line = response.readline()
            if line == "\r\n":
                break

        body = response.read()
        s.close()
        return body
    
    def origin(self):
        return f"{self.scheme}://{self.host}:{self.port}"

class Text:
    def __init__(self, text, parent):
        self.text = text
        self.parent = parent

class Element:
    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attributes = attrs
        self.children = []
        self.parent = parent

class AccessibilityNode:
    def __init__(self, node):
        self.node = node
        self.children = []
        self.text = ""
        self.role = self.compute_role()
        self.build()

    def compute_role(self):
        if isinstance(self.node, Text):
            return "text"
        if self.node.tag == "a":
            return "link"
        if self.node.tag == "button":
            return "button"
        if self.node.tag == "input":
            return "textbox"
        if self.node.tag == "img":
            return "image"
        return "generic"

    def build(self):
        if isinstance(self.node, Text):
            self.text = self.node.text
        elif isinstance(self.node, Element) and self.node.tag == "img":
            self.text = self.node.attributes.get("alt", "")
        else:
            for child in self.node.children:
                acc_child = AccessibilityNode(child)
                self.children.append(acc_child)

    def dump(self, indent=0):
        print(" " * indent + f"{self.role}: {self.text}")
        for child in self.children:
            child.dump(indent + 2)


class HTMLParser:
    def __init__(self, body):
        self.body = body
        self.stack = []

    def parse(self):
        root = Element("html", {}, None)
        self.stack.append(root)

        text = ""
        in_tag = False

        for c in self.body:
            if c == "<":
                if text.strip():
                    self.stack[-1].children.append(Text(text, self.stack[-1]))
                text = ""
                in_tag = True
            elif c == ">":
                in_tag = False
                self.handle_tag(text.strip())
                text = ""
            else:
                text += c

        return root

    def handle_tag(self, tag):
        if tag.startswith("/"):
            if len(self.stack) > 1:
                self.stack.pop()
            return

        parts = tag.split()
        name = parts[0]
        attrs = {}

        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                v = v.strip('"')
            else:
                k = p
                v = ""
            attrs[k] = v

        node = Element(name, attrs, self.stack[-1])
        self.stack[-1].children.append(node)

        if name not in ["br", "img", "input", "meta", "link"]:
            self.stack.append(node)

class JSContext:
    def __init__(self, tab):
        self.tab = tab

    def run(self, code):
        if "fetch(" in code:
            start = code.find("fetch(") + 6
            end = code.find(")", start)
            url = code[start:end].strip('"').strip("'")

            try:
                data = self.fetch(url)
                print("JS fetch sucesso:", data[:100])
            except Exception as e:
                print("Erro:", e)

        if "innerHTML" in code:
            body = self.tab.root
            body.children = [Text("Alterado via JS!", body)]
            self.tab.render()
    
    def fetch(self, url_str):
        url = URL(url_str)

        if url.origin() != self.tab.url.origin():
            raise Exception("Blocked by Same-Origin Policy")

        return url.request()

class Tab:
    def __init__(self, browser):
        self.browser = browser
        self.js = JSContext(self)

    def load(self, url):
        self.url = url

        body = url.request()
        self.root = HTMLParser(body).parse()

        self.accessibility_tree = AccessibilityNode(self.root)
        self.accessibility_tree.dump()

        self.run_scripts(self.root)
        self.render()

    def run_scripts(self, node):
        if isinstance(node, Element) and node.tag == "script":
            if node.children:
                code = node.children[0].text
                self.js.run(code)

        for c in getattr(node, "children", []):
            self.run_scripts(c)

    def render(self):
        self.display_list = []
        self.walk(self.root, 10, 10)

        self.browser.display_list = self.display_list
        self.browser.draw()

    def walk(self, node, x, y):
        if isinstance(node, Text):
            self.display_list.append((x, y, node.text))
            return y + 20

        for c in node.children:
            y = self.walk(c, x, y)
        return y

class Browser:
    def __init__(self):
        self.window = tkinter.Tk()
        self.accessibility_tree = None

        self.window.bind("<Tab>", self.tab_focus)
        self.focus_index = -1
        self.focusable = []

        self.address = tkinter.Entry(self.window)
        self.address.pack(fill="x")
        self.address.bind("<Return>", self.load)

        self.canvas = tkinter.Canvas(self.window, width=WIDTH, height=HEIGHT)
        self.canvas.pack()

        self.tab = Tab(self)

    def collect_focusable(self, node):
        if isinstance(node.node, Element):
            if node.node.tag in ["a", "input", "button"]:
                self.focusable.append(node)
        for child in node.children:
            self.collect_focusable(child)

    def tab_focus(self, e):
        if not self.accessibility_tree:
            return

        if not self.focusable:
            self.collect_focusable(self.accessibility_tree)

        if not self.focusable:
            return

        self.focus_index = (self.focus_index + 1) % len(self.focusable)
        focused = self.focusable[self.focus_index]

        print("Foco em:", focused.role, focused.text)

    def load(self, e):
        url = self.address.get()
        if "://" not in url:
            url = "http://" + url
        self.tab.load(URL(url))

    def draw(self):
        self.canvas.delete("all")

        for x, y, text in self.display_list:
            self.canvas.create_text(x, y, text=text, anchor="nw")

import sys

browser = Browser()
browser.address.insert(0, sys.argv[1])
browser.tab.load(URL(sys.argv[1]))

tkinter.mainloop()