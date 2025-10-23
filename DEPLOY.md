# 🚀 Развертывание AI Real Estate Bot

Инструкции по развертыванию бота на сервере.

## 📋 Требования

- **OS**: Ubuntu 20.04+ / Debian 10+ / CentOS 7+
- **Python**: 3.8+
- **RAM**: Минимум 512MB, рекомендуется 1GB+
- **Disk**: Минимум 1GB свободного места
- **Network**: Стабильное интернет-соединение

## 🔧 Развертывание на VPS/Dedicated

### 1. Подключение к серверу

```bash
ssh user@your-server-ip
```

### 2. Обновление системы

```bash
sudo apt update && sudo apt upgrade -y
```

### 3. Установка зависимостей

```bash
# Python и pip
sudo apt install python3 python3-pip python3-venv git -y

# Дополнительные библиотеки
sudo apt install build-essential libssl-dev libffi-dev python3-dev -y
```

### 4. Клонирование проекта

```bash
cd /opt
sudo git clone <your-repo-url> ai-realtor-bot
cd ai-realtor-bot
sudo chown -R $USER:$USER .
```

### 5. Настройка виртуального окружения

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 6. Настройка .env файла

```bash
cp .env.example .env
nano .env
```

Добавьте ваши ключи:
```env
API_ID=your_api_id
API_HASH=your_api_hash
OPENAI_API_KEY=sk-...
SUPABASE_URL=https://qyvioztatmdxkyblwyve.supabase.co
SUPABASE_KEY=your_key
```

### 7. Первый запуск (для авторизации)

```bash
python main.py
```

Введите номер телефона и код подтверждения.
После успешной авторизации нажмите `Ctrl+C`.

### 8. Настройка systemd service

Создайте файл службы:

```bash
sudo nano /etc/systemd/system/ai-realtor-bot.service
```

Добавьте:

```ini
[Unit]
Description=AI Real Estate Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/opt/ai-realtor-bot
Environment="PATH=/opt/ai-realtor-bot/venv/bin"
ExecStart=/opt/ai-realtor-bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Замените `your_username` на ваше имя пользователя.

### 9. Запуск службы

```bash
# Перезагрузить systemd
sudo systemctl daemon-reload

# Включить автозапуск
sudo systemctl enable ai-realtor-bot

# Запустить службу
sudo systemctl start ai-realtor-bot

# Проверить статус
sudo systemctl status ai-realtor-bot
```

### 10. Просмотр логов

```bash
# Логи systemd
sudo journalctl -u ai-realtor-bot -f

# Логи бота
tail -f /opt/ai-realtor-bot/logs/bot_*.log
```

## 🔄 Обновление бота

```bash
cd /opt/ai-realtor-bot

# Остановить бота
sudo systemctl stop ai-realtor-bot

# Получить обновления
git pull

# Активировать venv
source venv/bin/activate

# Обновить зависимости
pip install -r requirements.txt --upgrade

# Запустить бота
sudo systemctl start ai-realtor-bot

# Проверить статус
sudo systemctl status ai-realtor-bot
```

## 🐳 Docker Deployment (Опционально)

### 1. Создайте Dockerfile

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . .

# Create logs directory
RUN mkdir -p logs

CMD ["python", "main.py"]
```

### 2. Создайте docker-compose.yml

```yaml
version: '3.8'

services:
  bot:
    build: .
    container_name: ai-realtor-bot
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./logs:/app/logs
      - ./sessions:/app
    environment:
      - PYTHONUNBUFFERED=1
```

### 3. Запустите контейнер

```bash
# Сборка
docker-compose build

# Первый запуск (для авторизации)
docker-compose run --rm bot

# Постоянный запуск
docker-compose up -d

# Просмотр логов
docker-compose logs -f
```

## 📊 Мониторинг

### 1. Проверка работы бота

```bash
# Статус службы
sudo systemctl status ai-realtor-bot

# Живые логи
sudo journalctl -u ai-realtor-bot -f

# Проверка процесса
ps aux | grep python
```

### 2. Мониторинг ресурсов

```bash
# CPU и RAM
top

# Или более удобный htop
sudo apt install htop -y
htop
```

### 3. Проверка дискового пространства

```bash
df -h
du -sh /opt/ai-realtor-bot/logs/*
```

## 🔒 Безопасность

### 1. Firewall

```bash
# Установить UFW
sudo apt install ufw -y

# Разрешить SSH
sudo ufw allow 22/tcp

# Включить firewall
sudo ufw enable

# Проверить статус
sudo ufw status
```

### 2. Ограничение прав

```bash
# Создать отдельного пользователя для бота
sudo useradd -m -s /bin/bash botuser

# Передать права на директорию
sudo chown -R botuser:botuser /opt/ai-realtor-bot

# Обновить systemd service (в User= указать botuser)
```

### 3. Регулярные бэкапы

```bash
# Создать скрипт бэкапа
cat > /opt/backup-bot.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Бэкап session файлов и .env
tar -czf $BACKUP_DIR/bot_backup_$DATE.tar.gz \
    /opt/ai-realtor-bot/*.session* \
    /opt/ai-realtor-bot/.env

# Удалить старые бэкапы (старше 7 дней)
find $BACKUP_DIR -name "bot_backup_*.tar.gz" -mtime +7 -delete
EOF

chmod +x /opt/backup-bot.sh

# Добавить в cron (ежедневно в 3:00)
crontab -e
# Добавить: 0 3 * * * /opt/backup-bot.sh
```

## 🛠️ Устранение неполадок

### Бот не запускается

```bash
# Проверить логи
sudo journalctl -u ai-realtor-bot -n 50

# Проверить права
ls -la /opt/ai-realtor-bot

# Проверить .env
cat /opt/ai-realtor-bot/.env
```

### Ошибки авторизации

```bash
# Удалить session файлы
rm /opt/ai-realtor-bot/*.session*

# Запустить вручную для переавторизации
cd /opt/ai-realtor-bot
source venv/bin/activate
python main.py
```

### Проблемы с OpenAI API

```bash
# Проверить квоту API
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"
```

### Высокое использование RAM

```bash
# Перезапустить бота
sudo systemctl restart ai-realtor-bot

# Очистить кэш
cd /opt/ai-realtor-bot
source venv/bin/activate
python -c "from database.supabase_client import db; db.clear_cache()"
```

## 📈 Масштабирование

### Для высоких нагрузок:

1. **Увеличьте ресурсы сервера**
   - RAM: 2GB+
   - CPU: 2+ cores

2. **Оптимизируйте настройки**
   ```python
   # В config/settings.py
   COMPLEXES_PER_BATCH = 2  # Меньше за раз
   MAX_RENDERS_PER_COMPLEX = 3  # Меньше фото
   ```

3. **Используйте Redis для кэша** (опционально)
   - Установите Redis
   - Настройте кэширование через Redis вместо памяти

## 💡 Рекомендации

1. ✅ Используйте `screen` или `tmux` для ручного запуска
2. ✅ Регулярно обновляйте зависимости
3. ✅ Мониторьте логи на ошибки
4. ✅ Делайте регулярные бэкапы
5. ✅ Используйте отдельного пользователя для бота
6. ✅ Настройте мониторинг (Prometheus + Grafana)

---

**Полезные команды:**

```bash
# Перезапуск
sudo systemctl restart ai-realtor-bot

# Остановка
sudo systemctl stop ai-realtor-bot

# Проверка статуса
sudo systemctl status ai-realtor-bot

# Просмотр логов
sudo journalctl -u ai-realtor-bot -f
```