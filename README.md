# Telegram Username Hunter

MVP Telegram-бота, который генерирует username, проверяет их через официальный MTProto-метод `account.checkUsername`, отделяет коллекционные имена Fragment от действительно свободных и ранжирует результаты по привлекательности.

## Возможности

- `/check username` — проверка одного имени и полный скоринг.
- `/hunt premium 10` — генерация, предварительное ранжирование и поиск перспективных свободных вариантов.
- `/top` — лучшие свободные варианты из локальной истории.
- Категории: `premium`, `brandable`, `dictionary`, `numeric`, `mixed`, `pattern`.
- Статусы: свободен, занят, продаётся на Fragment, некорректный, ошибка.
- SQLite-история проверок.

## Важное ограничение

Обычный Bot API не предоставляет надёжный метод проверки свободного username. Проект использует пользовательскую MTProto-сессию Telethon. При первом запуске Telegram запросит код авторизации в консоли. Используйте отдельный аккаунт, разумную задержку и не запускайте массовое сканирование: Telegram может вернуть `FLOOD_WAIT`.

Оценка `1–10` — эвристика привлекательности, а не цена продажи. Диапазон цены в TON рассчитывается отдельно по типу имени, длине и скорингу. Для обычного свободного username это ориентир потенциальной перепродажи после превращения имени в collectible, а не текущая цена, оферта Fragment или гарантия продажи.

## Запуск

1. Создайте бота через `@BotFather` и получите `BOT_TOKEN`.
2. Получите `TELEGRAM_API_ID` и `TELEGRAM_API_HASH` в кабинете Telegram API.
3. Подготовьте окружение:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

4. Заполните `.env` и запустите:

```powershell
python main.py
```

## Запуск через Docker

1. Создайте конфигурацию и заполните Telegram-ключи:

```powershell
Copy-Item .env.example .env
```

2. Соберите образ:

```powershell
docker compose build
```

3. При первом запуске выполните интерактивную авторизацию пользовательской Telegram-сессии:

```powershell
docker compose run --rm bot
```

Введите код, который Telegram пришлёт в приложение. Если включена двухэтапная аутентификация, контейнер также запросит пароль. Сессия сохранится в Docker volume и повторно вводить код обычно не потребуется.

4. Остановите интерактивный контейнер через `Ctrl+C` и запустите бота в фоне:

```powershell
docker compose up -d
docker compose logs -f bot
```

Остановка:

```powershell
docker compose down
```

Данные SQLite и Telegram-сессия хранятся в именованных Docker volumes. Команда `docker compose down -v` удалит их вместе с авторизацией и историей проверок.

## Простой запуск на Ubuntu без Docker

```bash
git clone https://github.com/Bloodulon/search_bot.git
cd search_bot
chmod +x install.sh install-service.sh
./install.sh
nano .env
```

После заполнения `.env` выполните первую интерактивную авторизацию:

```bash
.venv/bin/python authorize.py --qr
```

В Telegram откройте `Настройки → Устройства → Подключить устройство` и отсканируйте QR-код из терминала. При включённой двухэтапной аутентификации введите пароль в терминале. После сообщения `Telegram authorization completed` установите фоновую службу:

```bash
./install-service.sh
```

Проверка состояния и логов:

```bash
sudo systemctl status username-hunter
journalctl -u username-hunter -f
```

Обновление:

```bash
cd ~/search_bot
git pull
.venv/bin/python -m pip install -r requirements.txt
sudo systemctl restart username-hunter
```

## Настройки

```dotenv
BOT_TOKEN=123456:token
TELEGRAM_API_ID=123456
TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
TELEGRAM_PHONE=+79990000000
TELEGRAM_SESSION=username_hunter
DATABASE_PATH=data/username_hunter.db
CHECK_DELAY_SECONDS=1.5
MAX_HUNT_COUNT=20
ALLOWED_USER_IDS=123456789
PASSIVE_HUNT_ENABLED=false
PASSIVE_HUNT_INTERVAL_SECONDS=1800
PASSIVE_HUNT_BATCH_SIZE=2
PASSIVE_HUNT_DAILY_LIMIT=40
PASSIVE_HUNT_MIN_SCORE=55
```

`CHECK_DELAY_SECONDS` принудительно не может быть меньше 0.5 секунды. Для реальной эксплуатации рекомендуется начинать с 2–3 секунд и небольших пакетов.

`ALLOWED_USER_IDS` — Telegram ID пользователей, которым разрешено запускать проверки, через запятую. Пустое значение открывает доступ всем, поэтому для рабочего бота укажите свой ID.

`PASSIVE_HUNT_ENABLED=true` включает осторожный фоновый поиск: по умолчанию 2 проверки каждые 30 минут и максимум 40 в сутки. Повторно уже просмотренные имена не проверяются, при ошибке Telegram текущий цикл останавливается. Telegram не публикует гарантированно безопасный лимит автоматических проверок, поэтому риск `FLOOD_WAIT` или ограничения аккаунта остаётся даже при низкой частоте.

## Тесты

```powershell
pytest -q
```

## Следующий этап

Для оценки рыночной цены нужна отдельная таблица подтверждённых продаж: username, категория, длина, дата, цена в TON/USD и источник. Не смешивайте выставленные цены, ставки и завершённые сделки.
