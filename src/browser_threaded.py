import threading
import time
import queue
import tkinter as tk

WIDTH, HEIGHT = 800, 600

class TaskRunner:
    def __init__(self):
        self.tasks = queue.Queue()
        self.running = True

        self.thread = threading.Thread(target=self.run, name="MainThread")
        self.thread.start()

    def schedule(self, callback, *args):
        self.tasks.put((callback, args))

    def run(self):
        while self.running:
            try:
                callback, args = self.tasks.get(timeout=0.1)
                callback(*args)
            except queue.Empty:
                continue

    def stop(self):
        self.running = False

class Tab:
    def __init__(self, browser):
        self.browser = browser
        self.task_runner = TaskRunner()
        self.display_list = []

    def load(self, url):
        print("Loading:", url)
        self.task_runner.schedule(self.render)

    def render(self):
        time.sleep(0.05)

        self.display_list = [
            ("text", 100, 100, "Hello from thread!")
        ]

        self.browser.commit(self, self.display_list)


class Browser:
    def __init__(self):
        self.window = tk.Tk()
        self.canvas = tk.Canvas(self.window, width=WIDTH, height=HEIGHT)
        self.canvas.pack()

        self.active_tab = Tab(self)
        self.display_list = []

        self.window.bind("<Down>", self.handle_scroll)

        self.schedule_animation_frame()

    def commit(self, tab, display_list):
        if tab == self.active_tab:
            self.display_list = display_list

    def draw(self):
        self.canvas.delete("all")

        for cmd in self.display_list:
            if cmd[0] == "text":
                _, x, y, text = cmd
                self.canvas.create_text(x, y, text=text)

    def schedule_animation_frame(self):
        self.draw()
        self.window.after(33, self.schedule_animation_frame)

    def handle_scroll(self, e):
        print("scroll event (browser thread)")

    def run(self):
        self.active_tab.load("http://example.org")
        self.window.mainloop()

if __name__ == "__main__":
    Browser().run()