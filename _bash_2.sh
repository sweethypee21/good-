# Клонирование репозитория
git clone https://github.com/yourusername/celery-redis-word-stats-compare.git
cd celery-redis-word-stats-compare

# Копирование .env файла
cp .env.example .env

# Запуск через Docker Compose
docker-compose up -d

# Выполнение миграций Alembic
docker-compose exec api alembic upgrade head

# Тестирование API
curl -X POST http://localhost:8000/api/jobs/ \
  -H "Content-Type: application/json" \
  -d '{"type": "WORD_STATS_COMPARE", "payload": {"left_job_id": "uuid1", "right_job_id": "uuid2"}}'