# قوانین Tagging و Metadata

هر Image ساخته‌شده توسط DockerLab سه نوع Tag می‌تواند داشته باشد:

1. **Base Tag:** `dockerlab/php:<version>-base` (مثال: `dockerlab/php:8.4-base`)
2. **Canonical Content Tag (تغییرناپذیر):** `dockerlab/php:<version>-p-<hash12>` (مثال: `dockerlab/php:8.5-p-2fcab329548d`)
3. **Friendly / Profile Alias Tags:**
   - بر پایه لیست مرتب‌شده Extensionها: `dockerlab/php:8.5-imagick-redis`
   - بر پایه نام Profile: `dockerlab/php:8.3-wordpress`، `dockerlab/php:8.5-development`، `dockerlab/php:8.5-full`

## Labelهای استاندارد داخل Imageها

- `org.dockerlab.managed=true` (پشتیبانی از `com.dockerlab.managed=true` در اسکریپت‌های آینده نیز لحاظ شده است)
- `org.dockerlab.component=php`
- `org.dockerlab.role=base|profile`
- `org.dockerlab.php.version=<8.3|8.4|8.5>`
- `org.dockerlab.composer.version=2.11`
- `org.dockerlab.manifest.hash=<sha256>` (روی Base)
- `org.dockerlab.base.hash=<sha256>` (روی Profile)
- `org.dockerlab.profile.hash=<sha256>` (روی Profile)
- `org.dockerlab.extensions=<sorted_csv>`
