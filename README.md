🚲 UrbanFlow USA — краткое ТЗ
Идея

Сервис анализирует, как погода влияет на доступность велосипедов в городских bike-sharing системах США.

Источники данных
1. CityBikes API

Получаем:

город
станция
координаты
free_bikes
empty_slots
timestamp
2. Open-Meteo API

Получаем:

температура
влажность
ветер
осадки
давление
Архитектура
CityBikes API
      +
Open-Meteo API
      ↓
Collector
      ↓
PostgreSQL
      ↓
ML Models
      ↓
FastAPI
      ↓
Streamlit

Полностью соответствует архитектуре проекта DataPulse.

ML-задачи
1. Регрессия

Предсказать:

Количество доступных велосипедов через 1 час

Метрики:

MAE
RMSE
2. Классификация

Предсказать:

Хороший день для велопрогулки?

Результат:

Good Day / Bad Day

Метрика:

Accuracy
3. Корреляционный анализ

Показать связь:

Температура ↔ велосипеды
Дождь ↔ велосипеды
Ветер ↔ велосипеды
4. Детекция аномалий

Находим:

Резкое исчезновение велосипедов
Необычный спрос
UI — 3 страницы
1. Current Status

Показываем:

KPI карточки
Available Bikes
Occupancy
Temperature
Rain
Rideability Score
рекомендацию

Пример:

🟢 Good day for biking
карта станций
таблица станций
время последнего обновления
2. Trends & Weather Analytics

Показываем:

Это уже полноценный Data Engineering + ML + Dashboard проект и закрывает практически все критерии.