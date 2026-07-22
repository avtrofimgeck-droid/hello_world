import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox
from collections import defaultdict
import mutagen

# ------------------------------------------------------------
# 1. Чтение тега "Название" из файла
# ------------------------------------------------------------
def get_title_from_file(file_path):
    """Возвращает название из тегов или None, если тег отсутствует."""
    try:
        audio = mutagen.File(file_path)
        if audio is None:
            return None
        # Пробуем разные ключи в зависимости от формата
        tags = audio.tags if hasattr(audio, 'tags') else {}
        # Для ID3 (MP3)
        if 'TIT2' in tags:
            return str(tags['TIT2'].text[0])
        # Для Vorbis (FLAC, OGG) и других
        if 'title' in tags:
            return str(tags['title'][0])
        # Для MP4 (M4A)
        if '\xa9nam' in tags:
            return str(tags['\xa9nam'][0])
        if '©nam' in tags:
            return str(tags['©nam'][0])
        # Если есть атрибут title (некоторые форматы)
        if hasattr(audio, 'title'):
            return str(audio.title)
    except Exception:
        pass
    return None

# ------------------------------------------------------------
# 2. Очистка имени файла по правилам
# ------------------------------------------------------------
def clean_filename(name):
    """
    Очищает имя (из тега или из имени файла) по обновлённым правилам:
    - / и \ заменяются на -
    - удаляется всё до последнего дефиса (включительно)
    - удаляются ? и !
    - удаляются скобки и их содержимое
    - _ заменяются на пробелы
    - удаляются все цифры
    - остаются только буквы, пробелы, дефисы и апострофы
    - лишние пробелы удаляются, каждое слово с заглавной
    """
    if not name:
        return "Без названия"

    # 1. Заменяем / и \ на -
    name = name.replace('/', '-').replace('\\', '-').replace('—', '-')

    # 2. Удаляем всё до последнего дефиса включительно
    if '-' in name:
        last_dash = name.rfind('-')
        name = name[last_dash+1:].strip()

    # 3. Удаляем ? и !
    name = name.replace('?', '').replace('!', '')

    # 4. Удаляем содержимое круглых и квадратных скобок
    name = re.sub(r'[\(\[].*?[\)\]]', '', name)

    # 5. Заменяем подчёркивания на пробелы
    name = name.replace('_', ' ')

    # 6. Удаляем только начальные цифры (до первой буквы)
    name = re.sub(r'^\d+', '', name)

    # 7. Оставляем только буквы, пробелы, дефисы, апострофы
    #cleaned_chars = []
    #for ch in name:
    #    if ch.isalpha() or ch.isspace() or ch in '-’\'':
    #        cleaned_chars.append(ch)
    #    else:
    #        cleaned_chars.append(' ')
    #name = ''.join(cleaned_chars)

    # 8. Сжимаем множественные пробелы в один
    name = re.sub(r'\s+', ' ', name)

    # 9. Убираем ведущие и замыкающие пробелы
    name = name.strip()

    # 10. Если после очистки имя пустое — заглушка
    if not name:
        return "Без названия"

    # 11. Приводим первую букву каждого слова к заглавной
    name = name.title()

    return name

# ------------------------------------------------------------
# 3. Основная логика переименования
# ------------------------------------------------------------
def process_files(file_paths):
    """Принимает список путей, переименовывает файлы по правилам."""
    if not file_paths:
        return

    # Собираем информацию по каждому файлу: (путь, новое_имя_без_расширения)
    file_info = []  # список (old_path, new_basename)
    for path in file_paths:
        dirname, filename = os.path.split(path)
        name, ext = os.path.splitext(filename)
        # Пытаемся получить название из тегов
        title = get_title_from_file(path)
        if title:
            new_name = clean_filename(title)   # теперь очищаем и Title
        else:
            new_name = clean_filename(name)
        # Если новое имя совпадает со старым (после очистки) – оставляем как есть
        # но мы всё равно добавим в список, чтобы обработать дубликаты
        file_info.append((path, new_name))

    # Группируем по директориям, чтобы обрабатывать дубликаты внутри каждой папки
    groups = defaultdict(list)
    for path, new_name in file_info:
        dirname = os.path.dirname(path)
        groups[dirname].append((path, new_name))

    # Для каждой директории разрешаем коллизии имён
    for dirname, items in groups.items():
        # Получаем все существующие файлы в директории (имена без расширения)
        existing_names = set()
        try:
            for fname in os.listdir(dirname):
                base, _ = os.path.splitext(fname)
                existing_names.add(base)
        except OSError:
            continue

        # Удаляем из existing_names те файлы, которые мы будем переименовывать
        # (чтобы они не мешали, если новое имя совпадает со старым)
        current_names = {os.path.splitext(os.path.basename(path))[0] for path, _ in items}
        existing_names.difference_update(current_names)

        # Словарь для хранения уже назначенных новых имён (чтобы избежать дублей внутри группы)
        assigned_names = set()

        # Проходим по каждому файлу в группе
        for path, new_name in items:
            # Если новое имя совпадает с текущим именем файла и оно не занято другими,
            # то можно не переименовывать
            base, _ = os.path.splitext(os.path.basename(path))
            if new_name == base and new_name not in existing_names and new_name not in assigned_names:
                assigned_names.add(new_name)
                continue  # переименование не требуется

            # Проверяем, не занято ли имя (существующими файлами или уже назначенными)
            final_name = new_name
            suffix = 1
            while (final_name in existing_names) or (final_name in assigned_names):
                final_name = f"{new_name} ({suffix})"
                suffix += 1

            # Назначаем окончательное имя
            assigned_names.add(final_name)
            new_path = os.path.join(dirname, final_name + os.path.splitext(path)[1])

            # Переименовываем файл
            try:
                os.rename(path, new_path)
            except Exception as e:
                # Если ошибка, показываем сообщение, но продолжаем
                messagebox.showerror("Ошибка переименования",
                                     f"Не удалось переименовать:\n{path}\n\n{str(e)}")
                continue

# ------------------------------------------------------------
# 4. GUI и обработка выбора файлов
# ------------------------------------------------------------
class MusicRenamerApp:
    def __init__(self, root):
        self.root = root
        root.title("Переименование музыкальных файлов")
        root.geometry("400x150")
        root.resizable(False, False)

        label = tk.Label(root, text="Выберите музыкальные файлы для переименования",
                         font=("Arial", 12))
        label.pack(pady=10)

        btn = tk.Button(root, text="Выбрать файлы и переименовать",
                        command=self.select_files, font=("Arial", 11), bg="#e0e0e0")
        btn.pack(pady=20)

        self.status = tk.Label(root, text="", font=("Arial", 10), fg="green")
        self.status.pack()

    def select_files(self):
        # Открываем диалог выбора файлов (можно фильтровать по расширениям)
        file_types = (
            ("Музыкальные файлы", "*.mp3 *.flac *.ogg *.m4a *.wav *.aac *.wma"),
            ("Все файлы", "*.*")
        )
        files = filedialog.askopenfilenames(title="Выберите файлы",
                                            filetypes=file_types)
        if not files:
            self.status.config(text="Файлы не выбраны", fg="orange")
            return

        self.status.config(text="Идёт обработка...", fg="blue")
        self.root.update()

        try:
            process_files(list(files))
            self.status.config(text=f"Успешно переименовано {len(files)} файлов", fg="green")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Произошла ошибка:\n{str(e)}")
            self.status.config(text="Ошибка", fg="red")

# ------------------------------------------------------------
# 5. Запуск
# ------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = RenameApp(root)
    root.mainloop()