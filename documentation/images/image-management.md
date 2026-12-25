# Image Management

[English](#english) | [فارسی](#فارسی)

---

# English

Commands for listing and inspecting DockerLab-managed images and checking shared image IDs or container usage before deletion.

```bash
# List all DockerLab-managed images
docker images --filter label=org.dockerlab.managed=true --format 'table {{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.Size}}'

# Full inspection of an image (labels, hash, PHP, Composer, extensions, and FPM)
cd ~/DockerLab/infrastructure/php
./scripts/inspect-image.sh 8.5 redis imagick
./scripts/inspect-image.sh --image dockerlab/php:8.4-base
```

## Identifying Shared Images

Multiple tags can point to the same **Image ID** (for example `8.5-imagick`, `8.5-wordpress`, and `8.5-p-cbccffb39026`). To check quickly:

```bash
docker image inspect dockerlab/php:8.5-imagick dockerlab/php:8.5-wordpress --format '{{.RepoTags}} -> {{.Id}}'
```

Before deleting any image, always check whether any container (running or stopped) uses it:

```bash
docker ps -a --filter ancestor=dockerlab/php:8.5-base
```

## Removing an Image vs. Removing a Container

Removing a container deletes only the runtime instance; the image stays intact. An image can only be removed when no container references it, and removing an image never deletes data inside Volumes.

---

<div dir="rtl" align="right">

# فارسی

دستورات فهرست‌کردن و بررسی کامل Imageهای مدیریت‌شده توسط DockerLab:

```bash
# مشاهده تمام Imageهای مدیریت‌شده DockerLab
docker images --filter label=org.dockerlab.managed=true --format 'table {{.Repository}}\t{{.Tag}}\t{{.ID}}\t{{.Size}}'

# بررسی کامل یک Image (Label، Hash، PHP، Composer، Extensionها و FPM)
cd ~/DockerLab/infrastructure/php
./scripts/inspect-image.sh 8.5 redis imagick
./scripts/inspect-image.sh --image dockerlab/php:8.4-base
```

## تشخیص Imageهای مشترک

چند Tag می‌توانند به یک **Image ID** یکسان اشاره کنند (مثلاً `8.5-imagick`، `8.5-wordpress` و `8.5-p-cbccffb39026`). برای بررسی سریع:

```bash
docker image inspect dockerlab/php:8.5-imagick dockerlab/php:8.5-wordpress --format '{{.RepoTags}} -> {{.Id}}'
```

همچنین قبل از حذف هر Image، همیشه بررسی کنید آیا Containerی (فعال یا متوقف) از آن استفاده می‌کند:

```bash
docker ps -a --filter ancestor=dockerlab/php:8.5-base
```

## تفاوت حذف Image و حذف Container

حذف Container فقط نمونه اجرایی را پاک می‌کند؛ Image سر جایش می‌ماند. حذف Image فقط وقتی ممکن است که هیچ Containerی از آن استفاده نکند و هیچ داده‌ای داخل Volumeها با حذف Image از بین نمی‌رود.

</div>
