# main.py

import tkinter as tk
from rename_music import MusicRenamerApp
from rename_folders import FoldersRenamerApp
from move_music import FileMoverApp

class RoundedButton(tk.Canvas):
    """
    Кастомная кнопка с закруглёнными углами и цветом фона.
    При наведении меняет цвет, текст остаётся чёрным.
    """
    def __init__(self, master, text, command, color="#4CAF50", hover_color="#66BB6A",
                 width=200, height=50, corner_radius=15, font=("Arial", 12, "bold")):
        super().__init__(master, width=width, height=height, highlightthickness=0, relief="flat")
        self.command = command
        self.color = color
        self.hover_color = hover_color
        self.corner_radius = corner_radius
        self.text = text
        self.font = font
        self.width = width
        self.height = height

        # Рисуем начальное состояние
        self.draw_button(color)

        # Привязываем события
        self.bind("<Button-1>", self.on_click)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)

    def draw_button(self, bg_color):
        """Очищает холст и рисует закруглённый прямоугольник с текстом."""
        self.delete("all")  # удаляем всё, что было нарисовано
        x1, y1 = 0, 0
        x2, y2 = self.width, self.height
        radius = self.corner_radius
        # Создаём точки для закруглённого многоугольника
        points = [
            x1+radius, y1,
            x2-radius, y1,
            x2, y1,
            x2, y1+radius,
            x2, y2-radius,
            x2, y2,
            x2-radius, y2,
            x1+radius, y2,
            x1, y2,
            x1, y2-radius,
            x1, y1+radius,
            x1, y1
        ]
        # Рисуем фон
        self.create_polygon(points, fill=bg_color, outline=bg_color, smooth=True)
        # Рисуем текст чёрным цветом
        self.create_text(self.width//2, self.height//2, text=self.text,
                         font=self.font, fill="black", anchor="center")

    def on_click(self, event):
        if self.command:
            self.command()

    def on_enter(self, event):
        self.draw_button(self.hover_color)

    def on_leave(self, event):
        self.draw_button(self.color)


class MainApp:
    def __init__(self, root):
        self.root = root
        root.title("Утилиты переименования")
        root.geometry("320x370")
        root.resizable(False, False)

        # Заголовок
        title = tk.Label(root, text="Выберите действие", font=("Arial", 16, "bold"))
        title.pack(pady=15)

        # Кнопка 1: Переименовать музыку (зелёная)
        btn_music = RoundedButton(
            root,
            text="🎵 Переименовать музыку",
            command=self.open_music_renamer,
            color="#2E7D32",
            hover_color="#43A047",
            width=250, height=50, corner_radius=20
        )
        btn_music.pack(pady=8)

        # Кнопка 2: Переименовать папки (синяя)
        btn_folders = RoundedButton(
            root,
            text="📁 Переименовать папки",
            command=self.open_folders_renamer,
            color="#1565C0",
            hover_color="#1E88E5",
            width=250, height=50, corner_radius=20
        )
        btn_folders.pack(pady=8)

        # Кнопка 3: Переместить музыку (оранжевая) – теперь другой эмодзи 🚚
        btn_move = RoundedButton(
            root,
            text="📤 Переместить музыку",
            command=self.open_move_music,
            color="#E65100",
            hover_color="#FB8C00",
            width=250, height=50, corner_radius=20
        )
        btn_move.pack(pady=8)

        # Нижний текст
        footer = tk.Label(root, text="Нажмите кнопку для запуска", font=("Arial", 9), fg="gray")
        footer.pack(pady=10)

    def open_music_renamer(self):
        win = tk.Toplevel(self.root)
        MusicRenamerApp(win)

    def open_folders_renamer(self):
        win = tk.Toplevel(self.root)
        FoldersRenamerApp(win)

    def open_move_music(self):
        win = tk.Toplevel(self.root)
        FileMoverApp(win)


if __name__ == "__main__":
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()