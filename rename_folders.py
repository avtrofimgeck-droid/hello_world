import os
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import threading
import ctypes
from functools import cmp_to_key

# Загружаем shlwapi.dll и получаем функцию StrCmpLogicalW
shlwapi = ctypes.windll.shlwapi
StrCmpLogicalW = shlwapi.StrCmpLogicalW
StrCmpLogicalW.argtypes = (ctypes.c_wchar_p, ctypes.c_wchar_p)
StrCmpLogicalW.restype = ctypes.c_int

def cmp_logical(s1, s2):
    return StrCmpLogicalW(s1, s2)


class FoldersRenamerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Переименование папок по содержимому")
        self.root.geometry("720x600")

        self.folders = []

        top_frame = tk.Frame(root)
        top_frame.pack(pady=5)

        btn_add_one = tk.Button(top_frame, text="Добавить одну папку вручную",
                                command=self.add_single_folder)
        btn_add_one.pack(side=tk.LEFT, padx=5)

        btn_remove = tk.Button(top_frame, text="Удалить выбранную",
                               command=self.remove_selected)
        btn_remove.pack(side=tk.LEFT, padx=5)

        btn_clear = tk.Button(top_frame, text="Очистить список",
                              command=self.clear_list)
        btn_clear.pack(side=tk.LEFT, padx=5)

        btn_rename_all = tk.Button(top_frame, text="Переименовать все подпапки",
                                   command=self.start_rename_subfolders, bg="lightgreen")
        btn_rename_all.pack(side=tk.LEFT, padx=10)

        btn_rename = tk.Button(top_frame, text="Переименовать (по списку)",
                               command=self.start_rename, bg="lightblue")
        btn_rename.pack(side=tk.LEFT, padx=5)

        btn_copy_log = tk.Button(top_frame, text="Копировать лог",
                                 command=self.copy_log, bg="#f0f0f0")
        btn_copy_log.pack(side=tk.LEFT, padx=5)

        self.listbox = tk.Listbox(root, selectmode=tk.SINGLE, width=100)
        self.listbox.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        log_frame = tk.LabelFrame(root, text="Лог операций")
        log_frame.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True)

        self.log("СОВЕТ: используйте 'Переименовать все подпапки' для массовой обработки.")
        self.log("Либо добавляйте папки вручную и нажимайте 'Переименовать (по списку)'.")

    # ---------- Ручное добавление ----------
    def add_single_folder(self):
        folder = filedialog.askdirectory(title="Выберите одну папку")
        if folder:
            folder = os.path.normpath(folder)
            if folder not in self.folders:
                self.folders.append(folder)
                self.listbox.insert(tk.END, folder)
                self.log(f"Добавлена папка: {folder}")
            else:
                self.log(f"Папка уже в списке: {folder}")

    def remove_selected(self):
        selection = self.listbox.curselection()
        if not selection:
            self.log("Не выбрана папка для удаления.")
            return
        index = selection[0]
        folder = self.folders.pop(index)
        self.listbox.delete(index)
        self.log(f"Удалена папка: {folder}")

    def clear_list(self):
        self.folders.clear()
        self.listbox.delete(0, tk.END)
        self.log("Список папок очищен.")

    # ---------- Утилиты ----------
    def log(self, message):
        self.log_text.config(state='normal')
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state='disabled')

    def copy_log(self):
        content = self.log_text.get("1.0", tk.END).strip()
        if content:
            self.root.clipboard_clear()
            self.root.clipboard_append(content)
            self.log("✅ Лог скопирован в буфер обмена.")
        else:
            self.log("Лог пуст, нечего копировать.")

    def get_first_three(self, filename):
        """
        Извлекает код из имени файла (без расширения):
        - берётся первая часть до первого пробела (если пробел есть),
        - из неё удаляются все не-буквенно-цифровые символы,
        - берутся первые три символа (или все, если меньше трёх),
        - результат приводится к нижнему регистру.
        """
        base = os.path.splitext(filename)[0]          # имя без расширения
        # Если есть пробел, берём только часть до него (первая лексема)
        if ' ' in base:
            first_token = base.split(' ')[0]
        else:
            first_token = base
        # Удаляем всё, кроме букв и цифр
        filtered = ''.join(ch for ch in first_token if ch.isalnum())
        # Берём первые три (или все, если меньше)
        part = filtered[:3] if len(filtered) >= 3 else filtered
        result = part.lower()
        # ---- ОТЛАДОЧНЫЙ ВЫВОД ----
        self.log(f"   [get_first_three] '{filename}' -> основа: '{base}', токен: '{first_token}', отфильтровано: '{filtered}', результат: '{result}'")
        # -------------------------
        return result

    def generate_new_name(self, idx, first_file, last_file, empty):
        number = f"{idx:03d}"
        if empty:
            return f"{number} (---)"
        first_part = self.get_first_three(first_file)
        last_part = self.get_first_three(last_file)
        return f"{number} ({first_part}-{last_part})"

    def process_folders(self, folder_list, mode_name):
        self.log(f"=== Начало обработки ({mode_name}) ===")

        folder_list = [os.path.normpath(f) for f in folder_list]
        original_folders = set(folder_list)

        folder_info = []
        for folder in folder_list:
            try:
                files = [f for f in os.listdir(folder) if os.path.isfile(os.path.join(folder, f))]
                if not files:
                    folder_info.append((folder, None, None, True))
                    self.log(f"Папка {folder} пуста, будет помечена как (---)")
                else:
                    # Сортировка файлов по логике Windows (StrCmpLogicalW)
                    files_sorted = sorted(files, key=cmp_to_key(cmp_logical))
                    self.log(f"📂 Папка: {folder}")
                    self.log(f"   Список файлов (сортировка Windows): {files_sorted}")
                    first_file = files_sorted[0]
                    last_file = files_sorted[-1]
                    self.log(f"   Первый: '{first_file}' → код: '{self.get_first_three(first_file)}'")
                    self.log(f"   Последний: '{last_file}' → код: '{self.get_first_three(last_file)}'")
                    folder_info.append((folder, first_file, last_file, False))
            except Exception as e:
                self.log(f"Ошибка при чтении папки {folder}: {e}")
                return None

        # Сортировка папок по первому файлу (также через StrCmpLogicalW)
        def folder_cmp(item1, item2):
            if item1[3] and not item2[3]:
                return 1
            if not item1[3] and item2[3]:
                return -1
            name1 = item1[1] if item1[1] is not None else "zzzzzzzzzz"
            name2 = item2[1] if item2[1] is not None else "zzzzzzzzzz"
            return cmp_logical(name1, name2)

        folder_info = sorted(folder_info, key=cmp_to_key(folder_cmp))

        new_names = []
        for idx, (folder, first_file, last_file, empty) in enumerate(folder_info, start=1):
            if idx > 999:
                self.log("⚠️ Превышен лимит 999 папок. Обработка остановлена.")
                break
            base_name = self.generate_new_name(idx, first_file, last_file, empty)
            parent_dir = os.path.dirname(folder)
            new_path = os.path.join(parent_dir, base_name)
            new_path = os.path.normpath(new_path)

            if new_path == folder:
                self.log(f"Папка {folder} уже имеет правильное имя, пропущена.")
                continue

            new_names.append((folder, base_name, new_path))

        if not new_names:
            self.log("Нет папок для переименования.")
            return None

        # Разрешение конфликтов имён
        base_name_to_indices = {}
        for i, (old, base, new) in enumerate(new_names):
            base_name_to_indices.setdefault(base, []).append(i)

        for base, indices in base_name_to_indices.items():
            if len(indices) > 1:
                for j, idx in enumerate(indices[1:], start=1):
                    old, base_orig, _ = new_names[idx]
                    suffix = 1
                    while True:
                        candidate_base = f"{base_orig}_{suffix}"
                        candidate_path = os.path.join(os.path.dirname(old), candidate_base)
                        candidate_path = os.path.normpath(candidate_path)
                        taken = any(p == candidate_path for _, _, p in new_names)
                        if not taken and not os.path.exists(candidate_path) and candidate_path not in original_folders:
                            break
                        suffix += 1
                    new_names[idx] = (old, candidate_base, candidate_path)

        for i, (old, base, new_path) in enumerate(new_names):
            if os.path.exists(new_path) and new_path not in original_folders:
                suffix = 1
                while True:
                    candidate_base = f"{base}_{suffix}"
                    candidate_path = os.path.join(os.path.dirname(old), candidate_base)
                    candidate_path = os.path.normpath(candidate_path)
                    taken = any(p == candidate_path for _, _, p in new_names)
                    if not taken and not os.path.exists(candidate_path) and candidate_path not in original_folders:
                        break
                    suffix += 1
                new_names[i] = (old, candidate_base, candidate_path)
                self.log(f"Конфликт имён для {old}: новое имя изменено на {candidate_base}")

        # Переименование
        renamed_count = 0
        errors = []
        for old, base, new_path in new_names:
            try:
                if old == new_path:
                    continue
                os.rename(old, new_path)
                self.log(f"✅ Переименовано: {old} -> {new_path}")
                renamed_count += 1
            except Exception as e:
                self.log(f"❌ Ошибка при переименовании {old}: {e}")
                errors.append((old, str(e)))

        self.log(f"=== Обработка завершена. Переименовано {renamed_count} папок. Ошибок: {len(errors)} ===")
        if errors:
            self.log("Ошибки:")
            for old, err in errors:
                self.log(f"  {old}: {err}")

        return {
            'renamed_count': renamed_count,
            'errors': errors,
            'new_names': new_names
        }

    # ---------- Переименование по списку ----------
    def start_rename(self):
        if not self.folders:
            messagebox.showwarning("Предупреждение", "Список папок пуст.")
            return
        thread = threading.Thread(target=self.rename_from_list, daemon=True)
        thread.start()

    def rename_from_list(self):
        result = self.process_folders(self.folders, "ручной список")
        if result:
            new_folders = []
            for old, base, new_path in result['new_names']:
                new_folders.append(new_path if old != new_path else old)
            self.folders = new_folders
            self.listbox.delete(0, tk.END)
            for f in self.folders:
                self.listbox.insert(tk.END, f)

    # ---------- Переименование всех подпапок ----------
    def start_rename_subfolders(self):
        parent = filedialog.askdirectory(title="Выберите родительскую папку")
        if not parent:
            return
        parent = os.path.normpath(parent)
        try:
            subfolders = []
            for entry in os.listdir(parent):
                full_path = os.path.join(parent, entry)
                if os.path.isdir(full_path):
                    subfolders.append(os.path.normpath(full_path))
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось прочитать папку:\n{e}")
            return

        if not subfolders:
            messagebox.showinfo("Информация", "В выбранной папке нет вложенных папок.")
            return

        self.log(f"Найдено {len(subfolders)} подпапок в '{parent}'. Начинаем переименование...")
        thread = threading.Thread(target=self.rename_subfolders_thread, args=(subfolders,), daemon=True)
        thread.start()

    def rename_subfolders_thread(self, subfolders):
        result = self.process_folders(subfolders, "все подпапки")
        if result:
            new_folders = []
            for old, base, new_path in result['new_names']:
                new_folders.append(new_path if old != new_path else old)
            self.folders = new_folders
            self.listbox.delete(0, tk.END)
            for f in self.folders:
                self.listbox.insert(tk.END, f)
            self.log("Список обновлён новыми именами папок.")


def main():
    root = tk.Tk()
    app = FoldersRenamerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()