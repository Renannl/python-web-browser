import sdl2
import skia

WIDTH, HEIGHT = 800, 600

class Browser:
    def __init__(self):
        sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO)

        self.window = sdl2.SDL_CreateWindow(
            b"Browser",
            sdl2.SDL_WINDOWPOS_CENTERED,
            sdl2.SDL_WINDOWPOS_CENTERED,
            WIDTH,
            HEIGHT,
            sdl2.SDL_WINDOW_SHOWN
        )

        self.surface = sdl2.SDL_GetWindowSurface(self.window)

        self.sk_surface = skia.Surface.MakeRasterN32Premul(WIDTH, HEIGHT)
        self.canvas = self.sk_surface.getCanvas()

    def draw(self):
        self.canvas.clear(skia.ColorWHITE)

        paint = skia.Paint(
            Color=skia.ColorBLUE,
            Style=skia.Paint.kFill_Style
        )

        self.canvas.drawRect(skia.Rect.MakeXYWH(50, 50, 200, 100), paint)

        font = skia.Font(None, 24)
        paint.setColor(skia.ColorBLACK)
        self.canvas.drawString("Hello Browser!", 60, 120, font, paint)

        paint.setColor(skia.ColorRED)
        paint.setAlphaf(0.5)
        self.canvas.drawRect(skia.Rect.MakeXYWH(100, 80, 200, 100), paint)

        image = self.sk_surface.makeImageSnapshot()
        pixels = image.tobytes()

        sdl_surface = sdl2.SDL_CreateRGBSurfaceFrom(
            pixels,
            WIDTH,
            HEIGHT,
            32,
            WIDTH * 4,
            0x000000ff,
            0x0000ff00,
            0x00ff0000,
            0xff000000
        )

        sdl2.SDL_BlitSurface(sdl_surface, None, self.surface, None)
        sdl2.SDL_UpdateWindowSurface(self.window)

    def run(self):
        running = True
        event = sdl2.SDL_Event()

        while running:
            while sdl2.SDL_PollEvent(event):
                if event.type == sdl2.SDL_QUIT:
                    running = False

            self.draw()

        sdl2.SDL_Quit()


if __name__ == "__main__":
    Browser().run()