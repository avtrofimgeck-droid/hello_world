import os
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import ctypes
from ctypes import wintypes
from functools import cmp_to_key

# Загрузка функции StrCmpLogicalW из shlwapi.dll для естественной сортировки Windows
shlwapi = ctypes.windll.shlwapi
StrCmpLogicalW = shlwapi.StrCmpLogicalW
StrCmpLogicalW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
StrCmpLogicalW.restype = ctypes.c_int

def cmp_windows_insensitive(a, b):
    """Сравнение строк как в Windows Explorer, без учёта регистра."""
    return StrCmpLogicalW(a.lower(), b.lower())

class FileMoverApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Перемещение файлов на флешку")
        self.root.geometry("600x500")

        self.files = []          # выбранные файлы
        self.dest_dir = ""       # корень флешки
        self.log_entries = []    # строки для лога

        # Верхняя панель с выбором файлов и папки
        frame_top = tk.Frame(root)
        frame_top.pack(pady=5, fill=tk.X)

        self.btn_files = tk.Button(frame_top, text="Выбрать файлы", command=self.select_files, width=15)
        self.btn_files.pack(side=tk.LEFT, padx=5)

        self.lbl_files = tk.Label(frame_top, text="Файлы не выбраны", anchor="w", fg="blue")
        self.lbl_files.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        frame_dest = tk.Frame(root)
        frame_dest.pack(pady=5, fill=tk.X)

        self.btn_dest = tk.Button(frame_dest, text="Выбрать корневую папку", command=self.select_destination, width=15)
        self.btn_dest.pack(side=tk.LEFT, padx=5)

        self.lbl_dest = tk.Label(frame_dest, text="Папка не выбрана", anchor="w", fg="blue")
        self.lbl_dest.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        # Кнопка перемещения
        self.btn_move = tk.Button(root, text="Переместить файлы", command=self.move_files, width=20, bg="lightgreen")
        self.btn_move.pack(pady=10)

        # Область лога
        lbl_log = tk.Label(root, text="Лог операций:", anchor="w")
        lbl_log.pack(pady=(10,0), fill=tk.X)

        self.log_text = scrolledtext.ScrolledText(root, wrap=tk.WORD, height=12, state=tk.NORMAL)
        self.log_text.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        # Кнопка копирования лога
        btn_copy = tk.Button(root, text="Копировать лог", command=self.copy_log)
        btn_copy.pack(pady=5)

        # Статус
        self.lbl_status = tk.Label(root, text="", fg="green")
        self.lbl_status.pack()

        # Очищаем лог при старте
        self.clear_log()

    def clear_log(self):
        self.log_entries.clear()
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def append_log(self, text):
        self.log_entries.append(text)
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)  # прокрутка вниз
        self.log_text.config(state=tk.DISABLED)

    def copy_log(self):
        if not self.log_entries:
            messagebox.showinfo("Копирование", "Лог пуст.")
            return
        full_log = "\n".join(self.log_entries)
        self.root.clipboard_clear()
        self.root.clipboard_append(full_log)
        messagebox.showinfo("Копирование", "Лог скопирован в буфер обмена.")

    def select_files(self):
        self.files = filedialog.askopenfilenames(title="Выберите файлы для перемещения")
        if self.files:
            self.lbl_files.config(text=f"Выбрано файлов: {len(self.files)}")
        else:
            self.lbl_files.config(text="Файлы не выбраны")

    def select_destination(self):
        self.dest_dir = filedialog.askdirectory(title="Выберите корневую папку на флешке")
        if self.dest_dir:
            self.lbl_dest.config(text=self.dest_dir)
        else:
            self.lbl_dest.config(text="Папка не выбрана")

    def move_files(self):
        if not self.files:
            messagebox.showerror("Ошибка", "Сначала выберите файлы для перемещения.")
            return
        if not self.dest_dir or not os.path.isdir(self.dest_dir):
            messagebox.showerror("Ошибка", "Выберите существующую папку назначения.")
            return

        self.clear_log()
        self.append_log("Начинаем перемещение...")
        self.lbl_status.config(text="Работа...", fg="orange")
        self.root.update()

        # Сканируем подпапки первого уровня
        folder_ranges = {}  # путь_папки -> (min, max) или None
        for item in os.listdir(self.dest_dir):
            sub_path = os.path.join(self.dest_dir, item)
            if os.path.isdir(sub_path):
                file_names = [f for f in os.listdir(sub_path) if os.path.isfile(os.path.join(sub_path, f))]
                if file_names:
                    sorted_names = sorted(file_names, key=cmp_to_key(cmp_windows_insensitive))
                    folder_ranges[sub_path] = (sorted_names[0], sorted_names[-1])
                else:
                    folder_ranges[sub_path] = None

        moved_count = 0
        errors = []

        for file_path in self.files:
            if not os.path.isfile(file_path):
                err_msg = f"Файл не найден: {file_path}"
                errors.append(err_msg)
                self.append_log(f"ОШИБКА: {err_msg}")
                continue

            filename = os.path.basename(file_path)
            found_folder = None

            # Поиск подходящей папки по диапазону
            for sub_path, range_tuple in folder_ranges.items():
                if range_tuple is None:
                    continue
                min_name, max_name = range_tuple
                if cmp_windows_insensitive(filename, min_name) >= 0 and cmp_windows_insensitive(filename, max_name) <= 0:
                    found_folder = sub_path
                    break

            if found_folder is None:
                err_msg = f"Не найдена подходящая папка для файла '{filename}'"
                errors.append(err_msg)
                self.append_log(f"ОШИБКА: {err_msg}")
                continue

            dest_path = os.path.join(found_folder, filename)

            # Проверка существования файла с таким же именем
            if os.path.exists(dest_path):
                err_msg = f"Файл '{filename}' уже существует в папке '{os.path.basename(found_folder)}'"
                errors.append(err_msg)
                self.append_log(f"ОШИБКА: {err_msg}")
                continue

            # Выполняем перемещение
            try:
                shutil.move(file_path, dest_path)
                moved_count += 1
                self.append_log(f"Перемещён: {filename} -> {found_folder}")
                # Обновляем диапазон папки (только для успешно перемещённых)
                min_name, max_name = folder_ranges[found_folder]
                if cmp_windows_insensitive(filename, min_name) < 0:
                    folder_ranges[found_folder] = (filename, max_name)
                elif cmp_windows_insensitive(filename, max_name) > 0:
                    folder_ranges[found_folder] = (min_name, filename)
            except Exception as e:
                err_msg = f"Ошибка при перемещении '{filename}': {str(e)}"
                errors.append(err_msg)
                self.append_log(f"ОШИБКА: {err_msg}")

        # Подсчёт папок с >149 файлами
        result = []
        for sub_path in folder_ranges.keys():
            try:
                files_in_folder = [f for f in os.listdir(sub_path) if os.path.isfile(os.path.join(sub_path, f))]
                count = len(files_in_folder)
                if count > 149:
                    folder_name = os.path.basename(sub_path)
                    result.append(f"{folder_name}: {count} файлов")
            except OSError:
                pass

        # Итоговое сообщение
        self.append_log("---")
        if errors:
            self.append_log(f"Всего ошибок: {len(errors)}")
        self.append_log(f"Успешно перемещено: {moved_count}")

        if result:
            self.append_log("Папки с >149 файлами:")
            for line in result:
                self.append_log("  " + line)
        else:
            self.append_log("Нет папок с более чем 149 файлами.")

        self.lbl_status.config(text="Готово", fg="green")
        messagebox.showinfo("Завершено", f"Перемещено {moved_count} файлов.\nОшибок: {len(errors)}\nЛог доступен в окне.")

if __name__ == "__main__":
    root = tk.Tk()
    app = FileMoverApp(root)
    root.mainloop()