import tkinter as tk
import time

WIDTH, HEIGHT = 800, 600

class Browser:
    def __init__(self):
        self.window = tk.Tk()
        self.canvas = tk.Canvas(self.window, width=WIDTH, height=HEIGHT)
        self.canvas.pack()

        self.x = 50
        self.opacity = 0.1
        self.direction = 1

        self.window.after(16, self.animation_frame)

    def animation_frame(self):
        self.animate()
        self.draw()

        self.window.after(16, self.animation_frame)

    def animate(self):
        self.x += 2

        if self.x > 500:
            self.x = 50

        self.opacity += 0.01 * self.direction

        if self.opacity >= 1:
            self.opacity = 1
            self.direction = -1
        elif self.opacity <= 0.1:
            self.opacity = 0.1
            self.direction = 1

    def draw(self):
        self.canvas.delete("all")

        alpha = int(self.opacity * 255)
        color = f"#{alpha:02x}0000"

        self.canvas.create_rectangle(
            self.x, 100, self.x + 200, 200,
            fill=color, outline=""
        )

        self.canvas.create_text(
            200, 50,
            text=f"Opacity: {round(self.opacity, 2)}"
        )

    def run(self):
        self.window.mainloop()


if __name__ == "__main__":
    Browser().run()