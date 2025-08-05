import os
import time
import threading
import logging
from pathlib import Path
from queue import Queue

# Налаштовуємо базове логування
logger = logging.getLogger()
handler = logging.StreamHandler()
logger.addHandler(handler)
logger.setLevel(logging.DEBUG)

# Глобальні змінні
NUM_THREADS = 2                                   # Кількість потоків, які будуть створені
FILES_DIR = Path('../texts')                      # Шлях до папки з текстовими файлами
KEYWORDS_FILE = Path('../keywords.txt')           # Шлях до файлу зі списком ключових слів

# для завантаження ключових слів з файлу
def load_keywords(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return [line.strip().lower() for line in f if line.strip()]  # Повертаємо список слів у нижньому регістрі

# Основна робоча функція
def worker(file_queue: Queue, keywords, result_dict, lock):
    thread_name = threading.current_thread().name                # Назва поточного потоку
    while not file_queue.empty():                                # Поки черга файлів не порожня
        file_path = file_queue.get()                             # Отримуємо файл з черги
        try:
            logger.debug(f"[{thread_name}] Обробляю файл: {file_path}")  # Лог про початок обробки
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read().lower()                          # Зчитуємо текст з файлу у нижньому регістрі
                for word in keywords:                            # Перебираємо всі ключові слова
                    if word in text:                             # Якщо слово знайдено у тексті
                        with lock:                               # Блокування для запису
                            result_dict.setdefault(word, []).append(str(file_path))  # Додаємо файл до результатів
        except Exception as e:
            logger.error(f"[{thread_name}] Помилка при обробці {file_path}: {e}")  # Лог помилки
        finally:
            file_queue.task_done()                               # Позначаємо, що завдання з черги виконане

# Головна функція, яка запускає весь процес
def main():
    start_time = time.perf_counter()                                     # Час початку виконання
    keywords = load_keywords(KEYWORDS_FILE)                      # Завантажуємо ключові слова з файлу
    file_queue = Queue()                                         # Створюємо чергу файлів
    lock = threading.Lock()                                      # Створюємо блокування
    result_dict = {}                                             # Словник для зберігання результатів: слово -> список файлів

    # Додаємо всі .txt файли з папки в чергу
    for file in FILES_DIR.glob("*.txt"):
        file_queue.put(file)

    # Створюємо та запускаємо потоки
    threads = []
    for _ in range(NUM_THREADS):
        t = threading.Thread(target=worker, args=(file_queue, keywords, result_dict, lock))
        t.start()
        threads.append(t)

    file_queue.join()                                            # Очікуємо, поки всі задачі в черзі будуть оброблені

    for t in threads:
        t.join()                                                 # Очікуємо завершення всіх потоків

    end_time = time.perf_counter()                                     # Час завершення виконання
    logger.info(f"Час виконання (threading): {end_time - start_time:.6f} сек")  # Виводимо час

    # Виводимо результати
    logger.info("Результати пошуку:")
    for word, files in result_dict.items():
        logger.info(f"{word}: знайдено в {len(files)} файлах -> {files}")


if __name__ == '__main__':
    main()
