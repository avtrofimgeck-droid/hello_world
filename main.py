# main.py

import tkinter as tk
from rename_music import MusicRenamerApp
from rename_folders import FoldersRenamerApp

class MainApp:
    def __init__(self, root):
        self.root = root
        root.title("Утилиты переименования")
        root.geometry("300x150")
        root.resizable(False, False)

        btn_music = tk.Button(root, text="Переименовать музыку",
                              command=self.open_music_renamer,
                              font=("Arial", 12), width=20)
        btn_music.pack(pady=10)

        btn_folders = tk.Button(root, text="Переименовать папки",
                                command=self.open_folders_renamer,
                                font=("Arial", 12), width=20)
        btn_folders.pack(pady=10)

    def open_music_renamer(self):
        win = tk.Toplevel(self.root)
        MusicRenamerApp(win)  # передаём дочернее окно в конструктор

    def open_folders_renamer(self):
        win = tk.Toplevel(self.root)
        FoldersRenamerApp(win)

if __name__ == "__main__":
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()