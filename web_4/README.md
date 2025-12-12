# Лабораторная работа №4 — Вариант 18

Web‑сервис на Flask, который предоставляет REST API для спортивных состязаний по submission grappling и документируется с помощью Swagger (Flasgger). Проект демонстрирует:
- использование `Blueprint` для модульной части сайта (`sitepart`),
- автоматическую генерацию документации OpenAPI/Swagger через flasgger,
- простое файловое хранилище (JSON) с CRUD и базовой валидацией.

**Структура проекта и назначение файлов**

- `main.py`: **Точка входа** приложения; инициализирует Flask, регистрирует blueprints (`main`, `api`, `sitepart`) и подключает Flasgger (`/apidocs`). Содержит маршруты:
	- `/` — главная страница (рендер `templates/index.html`),
	- `/info/<about>/` — пример эндпоинта с описанием (используется в учебных целях),
	- `/api/competitions` и связанные CRUD маршруты (см. ниже).

- `services/storage.py`: **CompetitionStore** — простой JSON‑файловый стор с валидацией и CRUD:
	- `list(sort_by, order, filters)` — чтение с сортировкой и фильтрами,
	- `get(id)`, `create(payload)`, `update(id, payload)`, `delete(id)`,
	- `stats()` — вычисление min/max/avg/count для числовых полей.

- `sitepart/` — отдельный blueprint с собственной статикой и шаблонами:
	- `sitepart/sitepart.py`: маршрут `/sitepart/colors/<palette>/` (демонстрация docstring‑описания для Swagger) и `/sitepart/dashboard/` (рендер дашборда),
	- `sitepart/templates/sitepart/dashboard.html`: страница дашборда (использует JS для обращения к API),
	- `sitepart/static/` — статические ресурсы для дашборда (css/js).

- `templates/` — Jinja2 шаблоны:
	- `index.html` — главная страница проекта; содержит UI, график и таблицу, обращения к `/api/competitions` и `participantsChart` (Chart.js).
	- `base.html` — базовый шаблон (header/footer, подключение CSS/JS).

- `static/` — общая статика для сайта (CSS, изображения):
	- `static/main.css` — глобальные стили (цвета, таблицы, карточки API),
	- `static/kuromi/` — дополнительные ресурсы (логотипы и пр.).

- `data/` — исходные данные и набор CSV/JSON используемых датасетов:
	- `data/sports_competitions.json` — JSON‑хранилище, которое использует `CompetitionStore`,
	- дополнительные CSV (например `combined_competitions.csv`, `ADCC_2022 - Pgina1.csv`) — вспомогательные данные для исследований/демо.

- `Dockerfile` и `docker-compose.yml`: описывают контейнеризацию и проксирование через `nginx` (в `docker-compose.yml` сервисы `backend` и `nginx`).

- `nginx/default.conf`: конфигурация nginx, используемая в compose для проксирования и отдачи статики.

- `requirements.txt`: список Python‑зависимостей (`Flask<2.3`, `flasgger==0.9.5`).

- `README.md`: этот файл — краткое описание проекта, структуры и инструкций по запуску.

## Возможности API (кратко)

- `GET /api/competitions` — список соревнований (поддерживает `sort_by`, `order`, и некоторые фильтры),
- `POST /api/competitions` — добавить соревнование (требуемые поля описаны в Swagger модели `Competition`),
- `GET /api/competitions/<id>` — получить запись по идентификатору,
- `PUT /api/competitions/<id>` — обновить запись,
- `DELETE /api/competitions/<id>` — удалить запись,
- `GET /api/competitions/stats` — агрегированные статистики (min/max/avg/count) по числовым полям,
- `GET /sitepart/colors/<palette>/` — пример endpoint для демонстрации flasgger (возвращает палитры цветов),
- Swagger UI доступен по адресу `http://127.0.0.1:5000/apidocs` после запуска сервиса.

## Как запустить локально (PowerShell)

1) Создать и активировать виртуальное окружение:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Установить зависимости:

```powershell
pip install -r requirements.txt
```

3) Запустить приложение (разработческая версия):

```powershell
python main.py
```

Приложение будет доступно по `http://127.0.0.1:5000/`. Документация — `http://127.0.0.1:5000/apidocs`.

## Пояснения и рекомендации

- Если нужно строгая воспроизводимость окружения для лабораторной, зафиксируй `Flask==1.1.2` в `requirements.txt` (в методичке указана эта версия). Сейчас файл содержит `Flask<2.3`.
- Файловое JSON‑хранилище (`data/sports_competitions.json`) удобно для учебного задания; для продакшена рекомендую СУБД.
- При необходимости могу:
	- расширить `README` примерами запросов c `curl`/PowerShell,
	- автоматически принимать фильтрацию по всем query‑парам в `GET /api/competitions`,
	- перевести описания в Swagger на русский.

Если хочешь, внесу ещё примеры запросов в раздел "Примеры" (POST/PUT/DELETE) и обновлю `requirements.txt` под точные версии.

## Оперативные примеры и подсказки (обновлено)

Ниже — быстрые команды и пояснения, которые пригодятся при запуске через Docker и при отладке проблем с кодировкой JSON (русский текст).

- **Запуск через Docker (рекомендовано)**:

	- Построить и запустить сервисы:

		```powershell
		docker-compose up -d --build
		```

	- Просмотреть логи backend:

		```powershell
		docker logs web4_backend --tail 200
		```

- **Почему важно отправлять JSON в UTF-8**

	PowerShell (особенно Windows PowerShell 5.1) может по умолчанию использовать OEM/CP866 или Windows-1251 при передаче here-doc строк, из‑за чего кириллица превращается в вопросительные знаки. Чтобы этого не происходило, отправляйте payload в UTF-8 (см. примеры ниже).

- **Отправка корректного UTF-8 JSON (рекомендация — файл + curl.exe)**

	1. Сохраните payload в файл `payload.json` в кодировке UTF-8 (в PowerShell можно сделать так):

		```powershell
		$payload = @'
		{
			"name":"лрсшвысвс",
			"discipline":"ДЖИУ-ДЖИТСУ",
			"location":"Томск",
			"tier":"Word",
			"year":2025,
			"participants":16,
			"matches":15,
			"weight_class":"75",
			"winner":"СЕРГЕЙ",
			"attendance":10,
			"prize_pool_musd":1000
		}
		'@
		$payload | Out-File -FilePath payload.json -Encoding utf8
		```

	2. Отправьте файл через встроенный Windows `curl.exe` (через nginx на `http://localhost`):

		```powershell
		curl.exe -v -X POST "http://localhost/api/competitions" -H "Content-Type: application/json; charset=utf-8" --data-binary "@payload.json"
		```

	Этот способ гарантирует, что байты отправятся как есть (UTF‑8) и сервер сохранит кириллицу корректно.

- **Отправка запроса изнутри контейнера (альтернатива)**

	Можно выполнить Python‑скрипт внутри контейнера, чтобы запрос прошёл локально к backend:

	```powershell
	docker exec -i web4_backend python -c "import json,urllib.request; payload={'name':'лрсшвысвс','discipline':'ДЖИУ-ДЖИТСУ','location':'Томск','tier':'Word','year':2025,'participants':16,'matches':15,'weight_class':'75','winner':'СЕРГЕЙ','attendance':10,'prize_pool_musd':1000}; data=json.dumps(payload).encode('utf-8'); req=urllib.request.Request('http://127.0.0.1:5000/api/competitions', data=data, headers={'Content-Type':'application/json; charset=utf-8'}); print(urllib.request.urlopen(req).read().decode())"
	```

- **Отладка: посмотреть, что сервер получил**

	Добавлен endpoint `GET /debug/last_payload`, который возвращает последние сохранённые данные, которые сервер получил при парсинге POST/PUT:

	- `raw` — сырые байты в hex,
	- `decoded` — текст после декодирования (utf-8 или fallback),
	- `json` — разобранный JSON (pretty, utf-8).

	Пример запроса для просмотра:

	```powershell
	curl.exe http://localhost/debug/last_payload
	```

- **Изменения в docker-compose**

	Для того чтобы приложение могло сохранять `data/sports_competitions.json`, в `docker-compose.yml` смонтирована директория `./data` как записываемая:

	```yaml
	services:
		backend:
			volumes:
				- ./:/app:ro
				- ./data:/app/data:rw
	```

	Это позволяет держать исходный код контейнера в режиме `ro`, но дать приложению возможность сохранять и обновлять JSON‑файл в `./data`.

- **Ошибки теперь возвращаются в JSON**

	Сервер был обновлён: все ошибки возвращаются как JSON с полем `error` (и `trace` когда включён `debug`). Это упрощает диагностику из фронтенда.

Если хотите, могу дополнительно:
- добавить примеры запросов `PUT`/`DELETE` в раздел "Примеры";
- положить локальную копию Chart.js в `static/vendor` и включить автозагрузку локальной копии при блокировке CDN.
