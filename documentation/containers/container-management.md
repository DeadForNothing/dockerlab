# Container Management

[English](#english) | [فارسی](#فارسی)

---

# English

Common commands for listing, running, managing, inspecting, and safely removing containers in DockerLab.

```bash
# List all containers (running and stopped)
docker ps -a

# Run PHP-FPM
docker run -d --name my-php dockerlab/php:8.5-redis

# Stop, start, and restart
docker stop my-php
docker start my-php
docker restart my-php

# Open an interactive shell inside a container
docker exec -it my-php bash

# Run PHP CLI without creating a new persistent container (or directly from an image)
docker exec my-php php -v
docker run --rm --entrypoint php dockerlab/php:8.5-redis -v

# Test PHP-FPM configuration
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-redis -tt

# Safely remove a stopped container (without -v)
docker rm my-php
```

---

<div dir="rtl" align="right">

# فارسی

دستورات رایج برای مشاهده، اجرا، مدیریت، ورود به شل و حذف امن Containerها در DockerLab:

```bash
# فهرست تمام Containerها (در حال اجرا و متوقف)
docker ps -a

# اجرای PHP-FPM
docker run -d --name my-php dockerlab/php:8.5-redis

# توقف، روشن‌کردن و راه‌اندازی مجدد
docker stop my-php
docker start my-php
docker restart my-php

# ورود به Shell داخل Container
docker exec -it my-php bash

# اجرای PHP CLI بدون نیاز به Container جدید (یا از روی Image)
docker exec my-php php -v
docker run --rm --entrypoint php dockerlab/php:8.5-redis -v

# تست PHP-FPM
docker run --rm --entrypoint php-fpm dockerlab/php:8.5-redis -tt

# حذف امن یک Container متوقف (بدون -v)
docker rm my-php
```

</div>
