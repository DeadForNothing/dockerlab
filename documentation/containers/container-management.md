# مدیریت Containerها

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
