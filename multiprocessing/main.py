import time
import logging
from multiprocessing import Process, Queue, Lock, current_process
from pathlib import Path

# Налаштовуємо логер
logger = logging.getLogger()                 # Створюємо об'єкт логера
handler = logging.StreamHandler()            # Створюємо обробник для виводу логів у консоль
logger.addHandler(handler)                   # Додаємо обробник до логера
logger.setLevel(logging.DEBUG)               # Встановлюємо рівень логування DEBUG (відображати все)

# Кількість процесів
NUM_PROCESSES = 2                            # Вказуємо кількість процесів, які будуть запущені
FILES_DIR = Path('../texts')                 # Відносний шлях до папки з .txt файлами
KEYWORDS_FILE = Path('../keywords.txt')      # Відносний шлях до файлу зі списком ключових слів

# Функція для завантаження ключових слів
def load_keywords(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return [line.strip().lower() for line in f if line.strip()]       # У нижньому регістрі без пробілів

# Робоча функція для кожного процесу
def worker(file_list, keywords, queue, lock):
    name = current_process().name                                         # Отримуємо ім'я поточного процесу для логування
    for file_path in file_list:                                           # Проходимо по виданому списку файлів
        try:
            logger.debug(f"[{name}] Обробляю файл: {file_path}")          # Логуємо старт обробки файлу
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read().lower()
                for word in keywords:                                     # Перебираємо кожне ключове слово
                    count = text.count(word)                              # Рахуємо кількість входжень слова у текст
                    if count > 0:
                        with lock:                                        # Захищаємо Queue від одночасного запису
                            queue.put((word, str(file_path)))             # Кладемо пару (слово, шлях до файлу) у чергу
        except Exception as e:
            logger.error(f"[{name}] Помилка при обробці {file_path}: {e}")  # Логуємо помилку, якщо вона виникла

# Головна функція
def main():
    start_time = time.perf_counter()                                      # Старт таймера з високою точністю
    keywords = load_keywords(KEYWORDS_FILE)                               # Завантажуємо ключові слова з файлу
    all_files = list(FILES_DIR.glob("*.txt"))                             # Отримуємо список всіх .txt файлів з папки

    # Розбиваємо рівномірно список файлів між процесами

    file_chunks = [all_files[i::NUM_PROCESSES] for i in range(NUM_PROCESSES)]  # Розподіляємо файли по чанкам

    queue = Queue()                                                       # Створюємо чергу для обміну даними між процесами
    lock = Lock()                                                         # Створюємо блокування для контролю доступу до черги
    processes = []                                                        # Список для збереження процесів

    for chunk in file_chunks:
        p = Process(target=worker, args=(chunk, keywords, queue, lock))
        p.start()
        processes.append(p)                                               # Додаємо процес у список

    for p in processes:
        p.join()                                                          # Очікуємо завершення кожного процесу

    end_time = time.perf_counter()                                        # Завершуємо таймер

    # Формуємо фінальний словник результатів
    result_dict = {}                                                      # Ініціалізуємо порожній словник
    while not queue.empty():                                              # Поки черга не порожня
        word, file_path = queue.get()                                     # Отримуємо елемент з черги
        result_dict.setdefault(word, []).append(file_path)                # Додаємо файл до списку по ключовому слову

    logger.info(f"Час виконання (multiprocessing): {end_time - start_time:.6f} сек")  # Виводимо час виконання
    logger.info("Результати пошуку:")                                     # Виводимо заголовок результатів
    for word, files in result_dict.items():                               # Перебираємо словник результатів
        logger.info(f"{word}: знайдено в {len(files)} файлах -> {files}") # Виводимо інформацію по кожному слову

# Запускаємо тільки якщо скрипт виконується напряму
if __name__ == '__main__':
    main()
