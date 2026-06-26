# UrbanFlow

Мониторинг и прогноз bike-sharing систем в США.

Подробное описание проекта: [PROJECT.md](PROJECT.md).

---

## Быстрый запуск

### 1. Клонировать репозиторий

```bash
git clone <url-репозитория>
cd MVP
```

### 2. Создать `.env`

В корне проекта должен быть файл `.env` с настройками Postgres, PgBouncer и портов (`API_PORT`, `UI_PORT` и т.д.).

### 3. Скопировать веса модели

Положите готовый артефакт в:

```text
models/baseline_rf_v1.joblib
```

Файл не коммитится в репозиторий. Его можно взять из артефактов проекта или сгенерировать локально (см. раздел «Переобучение модели» ниже).

Без этого файла контейнер `api` не запустится.

### 4. Запустить стек

```bash
docker compose up --build
```

Первый запуск может занять несколько минут: сборка образов, миграции БД, первый цикл collector.

### 5. Открыть сервисы

| Сервис | URL |
|--------|-----|
| **UI (Streamlit)** | http://localhost:8501 |
| **API + Swagger** | http://localhost:8000/docs |
| **Adminer (БД)** | http://localhost:8080 |

Порты можно переопределить через `UI_PORT`, `API_PORT`, `ADMINER_PORT` в `.env`.

## API

Основные эндпоинты:

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/health` | Проверка доступности |
| `GET` | `/cities` | Список городов |
| `GET` | `/overview?city=...` | Текущий снимок города |
| `GET` | `/problem-stations?city=...` | Проблемные станции |
| `POST` | `/predict` | Прогноз на +1 час |
| `POST` | `/collect` | Запуск цикла сбора данных |

Интерактивная документация: http://localhost:8000/docs



Переобучение модели (опционально, нужен CSV в `data/` и ноутбук baseline):

```bash
poetry run python -c "
from api.model import Predictor, default_artifact_path, project_root
p = Predictor.from_data_path(project_root() / 'data/bike_weather_spring_2026.csv')
p.save_artifact(default_artifact_path())
print('Saved to', default_artifact_path())
"
```



