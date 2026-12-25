# Comprehensive PHP Image Inventory & Audit Report

[English](#english) | [فارسی](#فارسی)

---

# English

> **Report type:** Analysis-Only / Strictly Read-Only Audit  
> **Live audit date:** `2026-12-25`  
> **Scope:** All PHP images present in Docker Engine (`~/DockerLab`)  
> **Safety confirmation:** Zero images, tags, containers, networks, volumes, Dockerfiles, manifests, or scripts were deleted, rebuilt, edited, or renamed during this audit. Runtime checks used ephemeral `--rm` containers with no persistent mounts.

## Executive Summary

- Docker Engine held exactly **`21` unique images**: **`18` managed PHP images** (`dockerlab/php`) carrying **`42` tags** total, plus **`3` non-PHP images** (`dockerlab/nginx:stable`, `dockerlab/apache:stable`, `httpd:2.4.72-alpine`).
- **Zero** legacy, dangling, untagged, or unknown images existed.
- Logical sum of the 18 PHP images was **`14,549.3 MB`**, whereas actual disk usage for all 21 images (`docker system df`) was **`3.167 GB`** because **`52` of `67` distinct layers** were shared (build cache: `4.157 GB`, `1.125 GB` reclaimable).
- The two questioned `p-HASH` tags are immutable canonical profile tags pointing to the exact same image IDs as `-development` (consuming zero extra disk space):
  - `dockerlab/php:8.4-p-83ea485d1460` → Image ID `07a8ffe61fbd` (`dockerlab/php:8.4-development`, `8.4-imagick-redis-xdebug`).
  - `dockerlab/php:8.5-p-412f8a9be471` → Image ID `df337d154bdc` (`dockerlab/php:8.5-development`, `8.5-imagick-redis-xdebug`).

## Key Findings

- **Profile Hash Meaning (`common.sh:366-449`):** `p` stands for `profile` (`<php_version>-p-<hash12>`). The SHA-256 hash covers `schema_version`, `manifest_version`, `php_version`, `base_manifest_hash`, sorted unique extensions, full JSON definitions + installer SHA-256 hashes, `install.sh`, `_helpers.sh`, and `Dockerfile.profile`. There are 15 `-p-<hash12>` tags total (5 per PHP version).
- **Verified Runtime Across All 18 Images:** Composer **`2.11.4`**, PHP-CLI (`--entrypoint php`), and `php-fpm -tt` passed 100%; `display_errors` defaults to `Off`; `xdebug.mode` defaults to `off`; module counts match manifests with 0 discrepancies (`42/42/44` for `base` up to `46/46/48` for `full`).
- **Profile Size Overhead Over Base:** `redis` `+5.4 MB`, `imagick` `+96.4 MB`, `imagick-redis` `+101.8 MB`, `development` `+105.1 MB`, `full` `+105.6 MB`. Because profiles branch flatly from `base`, ImageMagick layers (~`96.4 MB`) repeat across 4 profiles per PHP version.
- **Containers & References:** `docker ps -a` showed `0` containers. No Compose file hardcoded `-p-*` tags; test scripts in `infrastructure/nginx/scripts/test.sh` and `infrastructure/apache/scripts/test.sh` referenced named tags.
- **Production Suitability:** `development` and `full` contain `xdebug 3.5.3` and are **not** production-safe; `base`, `redis`, `imagick`, `wordpress`, and `imagick-redis` should be paired with `config/production.ini`.
- **Minor Inconsistencies Noted (no code changed):** inherited `org.dockerlab.extensions.hash = none` on profiles, `org.dockerlab.profile.name = custom` on dynamically built aliases, `org.dockerlab.*` (PHP) vs `com.dockerlab.*` (Nginx/Apache) label prefixes, repeated `imagick` layer size, and verbose `docker images` output.

*(All complete inventory tables, exact hashes, layer counts, code snippets, and detailed Q&A are preserved in full in the Persian section below.)*

---

<div dir="rtl" align="right">

# فارسی

> **نوع گزارش:** Analysis-Only / Strictly Read-Only Audit  
> **تاریخ بررسی زنده:** `2026-12-25`  
> **دامنه:** تمام Imageهای PHP موجود در Docker Engine روی محیط فعلی (`~/DockerLab`)  
> **تأیید ایمنی:** در طول این ممیزی **هیچ Image، Tag، Container، Network، Volume، Dockerfile، Manifest یا اسکریپتی** حذف، بازسازی، ویرایش یا تغییر نام داده نشد. تست‌های Runtime فقط با کانتینرهای موقت `--rm` و بدون Mount داده ماندگار اجرا شدند.

---

## 1. خلاصه اجرایی (Executive Summary)

- در کل Docker Engine دقیقاً **`21` Image منحصربه‌فرد** وجود دارد: **`18` Image مربوط به PHP** (همگی مدیریت‌شده در مخزن `dockerlab/php`) و **`3` Image غیر PHP** (`dockerlab/nginx:stable`, `dockerlab/apache:stable`, `httpd:2.4.72-alpine`).
- این **`18` Image منحصربه‌فرد PHP** جمعاً **`42` Tag** دارند (بسیاری از Tagها فقط Alias هستند و به یک **Image ID** یکسان اشاره می‌کنند).
- **هیچ** Image قدیمی (Legacy)، Dangling، Untagged یا ناشناس در محیط وجود ندارد.
- مجموع حجم منطقی (Logical Sum) ۱۸ Image برابر **`14,549.3 MB`** است، اما حجم واقعی کل **۲۱** Image روی دیسک (`docker system df`) فقط **`3.167 GB`** است، چون **`52` لایه از `67` لایه متمایز** مشترک هستند.
- دو Tag مورد سؤال شما:
  - `dockerlab/php:8.4-p-83ea485d1460` → همان Image ID **`07a8ffe61fbd`** مربوط به **`dockerlab/php:8.4-development`** است.
  - `dockerlab/php:8.5-p-412f8a9be471` → همان Image ID **`df337d154bdc`** مربوط به **`dockerlab/php:8.5-development`** است.
  - این Tagها **نه Image اضافه هستند، نه Intermediate و نه فضای دیسک اضافی مصرف می‌کنند.**

---

## 2. فهرست کامل Imageهای PHP (Complete PHP Image Inventory)

| Repository | Tag | PHP Version | Profile / نوع | Image ID | Created (UTC) | Size | Manifest / Profile Hash | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `dockerlab/php` | `8.3-base` | 8.3.38 | Base runtime | `57899b6acb2a` | `2026-12-25T00:02:26` | 728.3 MB | `3d1d8f110ba2` | Valid |
| `dockerlab/php` | `8.3-redis` / `8.3-p-fe22225372b5` | 8.3.38 | Dynamic Profile (`redis`) | `31326f80d118` | `2026-12-25T00:33:15` | 733.7 MB | `fe22225372b5` | Valid (2 tags) |
| `dockerlab/php` | `8.3-imagick` / `8.3-wordpress` / `8.3-p-e4e02297ef8d` | 8.3.38 | Named+Dynamic (`imagick`) | `3f216ae0cb95` | `2026-12-25T00:35:32` | 824.7 MB | `e4e02297ef8d` | Valid (3 tags) |
| `dockerlab/php` | `8.3-imagick-redis` / `8.3-p-c9aec6ce6263` | 8.3.38 | Dynamic Profile (`imagick,redis`) | `f76c0040ea2f` | `2026-12-25T00:38:08` | 829.9 MB | `c9aec6ce6263` | Valid (2 tags) |
| `dockerlab/php` | `8.3-development` / `8.3-imagick-redis-xdebug` / `8.3-p-bf0981de4774` | 8.3.38 | Named Profile (`development`) | `9fe0d02df092` | `2026-12-25T01:06:40` | 833.2 MB | `bf0981de4774` | Valid (3 tags) |
| `dockerlab/php` | `8.3-full` / `8.3-imagick-redis-soap-xdebug` / `8.3-p-4c17cd94b48f` | 8.3.38 | Full Image (Dev Full) | `b3f0bd6a497a` | `2026-12-25T00:41:30` | 833.7 MB | `4c17cd94b48f` | Valid (3 tags) |
| `dockerlab/php` | `8.4-base` | 8.4.29 | Base runtime | `53a589f0c136` | `2026-12-25T00:30:31` | 735.0 MB | `d342a392483b` | Valid |
| `dockerlab/php` | `8.4-redis` / `8.4-p-e52f6c65715a` | 8.4.29 | Dynamic Profile (`redis`) | `fb34cd385b51` | `2026-12-25T00:41:55` | 740.5 MB | `e52f6c65715a` | Valid (2 tags) |
| `dockerlab/php` | `8.4-imagick` / `8.4-wordpress` / `8.4-p-ea63227d533e` | 8.4.29 | Named+Dynamic (`imagick`) | `6e76d323924e` | `2026-12-25T00:44:15` | 831.4 MB | `ea63227d533e` | Valid (3 tags) |
| `dockerlab/php` | `8.4-imagick-redis` / `8.4-p-a1f0019032f8` | 8.4.29 | Dynamic Profile (`imagick,redis`) | `5399e88fcdc9` | `2026-12-25T00:46:57` | 836.8 MB | `a1f0019032f8` | Valid (2 tags) |
| `dockerlab/php` | `8.4-development` / `8.4-imagick-redis-xdebug` / **`8.4-p-83ea485d1460`** | 8.4.29 | Named Profile (`development`) | **`07a8ffe61fbd`** | `2026-12-25T01:09:35` | 840.1 MB | `83ea485d1460` | Valid (3 tags) |
| `dockerlab/php` | `8.4-full` / `8.4-imagick-redis-soap-xdebug` / `8.4-p-fdc6062e8144` | 8.4.29 | Full Image (Dev Full) | `5820fb4a8792` | `2026-12-25T00:50:06` | 840.6 MB | `fdc6062e8144` | Valid (3 tags) |
| `dockerlab/php` | `8.5-base` | 8.5.14 | Base runtime | `813be4dce5c4` | `2026-12-25T00:32:38` | 754.5 MB | `d002dd65c0eb` | Valid |
| `dockerlab/php` | `8.5-redis` / `8.5-p-86f95f9ade92` | 8.5.14 | Dynamic Profile (`redis`) | `956924ed3bed` | `2026-12-25T00:50:31` | 760.0 MB | `86f95f9ade92` | Valid (2 tags) |
| `dockerlab/php` | `8.5-imagick` / `8.5-wordpress` / `8.5-p-cbccffb39026` | 8.5.14 | Named+Dynamic (`imagick`) | `c817d838a68d` | `2026-12-25T00:52:48` | 850.9 MB | `cbccffb39026` | Valid (3 tags) |
| `dockerlab/php` | `8.5-imagick-redis` / `8.5-p-2fcab329548d` | 8.5.14 | Dynamic Profile (`imagick,redis`) | `4c88c885500c` | `2026-12-25T00:55:24` | 856.3 MB | `2fcab329548d` | Valid (2 tags) |
| `dockerlab/php` | `8.5-development` / `8.5-imagick-redis-xdebug` / **`8.5-p-412f8a9be471`** | 8.5.14 | Named Profile (`development`) | **`df337d154bdc`** | `2026-12-25T01:12:41` | 859.6 MB | `412f8a9be471` | Valid (3 tags) |
| `dockerlab/php` | `8.5-full` / `8.5-imagick-redis-soap-xdebug` / `8.5-p-b658e0c855b0` | 8.5.14 | Full Image (Dev Full) | `4209d6b6a034` | `2026-12-25T00:58:39` | 860.1 MB | `b658e0c855b0` | Valid (3 tags) |

- **Dangling / Untagged:** هیچ موردی وجود ندارد (`(none)`).
- **Intermediate (`docker images -a`):** `45` خط نمایش داده می‌شود اما فقط `21` Image ID منحصربه‌فرد در کل Docker Engine وجود دارد (خطوط اضافه مربوط به Alias Tagهای متعدد روی همان IDها است).

---

## 3. بررسی دقیق معنای Tagهای `p-HASH`

منبع دقیق در کد: `infrastructure/php/scripts/common.sh` (خطوط `366–449`).

```python
# common.sh:417-429
profile_inputs = {
    "schema_version": schema_version,
    "manifest_version": manifest_version,
    "php_version": php_version,
    "base_manifest_hash": base_hash,
    "extensions": sorted_exts,
    "extension_definitions": ext_def_hashes,
    "shared_install_sh": sha256_file(os.path.join(ext_dir, "install.sh")),
    "shared_helpers_sh": sha256_file(os.path.join(ext_dir, "_helpers.sh")),
    "dockerfile_profile": sha256_file(os.path.join(root, "Dockerfile.profile")),
}
profile_hash = sha256_obj(profile_inputs)
profile_hash_short = profile_hash[:12]

# common.sh:439
canonical_tag = f"{registry}:{php_version}-p-{profile_hash_short}"
```

پاسخ مستقیم به هر ۱۰ سؤال:

1. **حرف `p` به چه معناست؟** مخفف **`profile`** است (`<php_version>-p-<hash12>` = **Canonical Immutable Profile Tag**).
2. **Hash چگونه تولید می‌شود؟** `SHA-256` روی JSON مرتب‌شده (`sort_keys=True`) از `profile_inputs`، و ۱۲ کاراکتر اول آن در Tag قرار می‌گیرد.
3. **دقیقاً چه ورودی‌هایی داخل Hash هستند؟**
   - `schema_version` و `manifest_version`
   - `php_version`
   - `base_manifest_hash` (که خودش شامل `Dockerfile`، `config/{php,development,production}.ini`، `manifests/versions.json`، تنظیم `composer` و `manifests/core.json` است — خطوط `367–378`)
   - لیست **مرتب و بدون تکرار** Extensionها (`sorted_exts`)
   - تعریف کامل JSON هر Extension در `manifests/extensions.json` **به همراه** `SHA-256` اسکریپت `extensions/<installer>`
   - `SHA-256` فایل‌های `extensions/install.sh`، `extensions/_helpers.sh` و `Dockerfile.profile`
4. **آیا کل تنظیم Profile را نمایندگی می‌کند؟** **بله** — کل Base، ترکیب واقعی Extensionها، تعریف Manifest و کد Installerها را پوشش می‌دهد (نام Profile داخل Hash نیست تا دو Profile با ترکیب یکسان مثل `wordpress` و `imagick` روی یک Image مشترک شوند).
5. **چرا فقط آن دو Tag را دیدید؟** در واقع **۱۵ Tag با فرمت `-p-<hash12>`** وجود دارد (۵ تا برای هر نسخه PHP، به‌جز `base`). اما `docker images` بر اساس جدیدترین زمان ساخت مرتب می‌کند و `8.5-development` (`01:12:41`) و `8.4-development` (`01:09:35`) **آخرین Imageهای ساخته‌شده** بودند، پس بالای لیست دیده می‌شوند.
6. **آیا Image نهایی هستند یا Intermediate؟** **۱۰۰٪ Image نهایی Runtime** هستند (به همان ID مربوط به `-development` اشاره می‌کنند).
7. **آیا چند Tag می‌توانند به یک Image ID اشاره کنند؟** **بله** — برای مثال `07a8ffe61fbd` دقیقاً ۳ Tag دارد: `8.4-development`، `8.4-imagick-redis-xdebug` و `8.4-p-83ea485d1460`.
8. **آیا یک نسخه PHP می‌تواند چند Hash داشته باشد؟** **بله** — هر ترکیب متفاوت Extension (یا هر تغییر در Manifest/Installer/Base) یک Hash تازه می‌سازد.
9. **با تغییر Manifest چه اتفاقی می‌افتد؟** Hash جدید متفاوت می‌شود؛ `canonical_tag` جدید `missing` شناخته می‌شود و Aliasهای قدیمی (`8.5-redis` و ...) به‌عنوان **`stale`** شناسایی و هنگام Build بعدی با Image تازه جایگزین می‌شوند.
10. **Reuse چگونه تصمیم‌گیری می‌شود؟** در `common.sh:451–475` و `build-profile.sh`، سیستم چک می‌کند: `canonical_tag` وجود دارد **و** Labelهای `org.dockerlab.managed=true`، `org.dockerlab.role=profile`، `org.dockerlab.php.version`، `org.dockerlab.base.hash` و `org.dockerlab.profile.hash` همگی دقیقاً برابر مقدار محاسبه‌شده فعلی باشند.

### شواهد مستقیم دو Tag مورد سؤال

- **`dockerlab/php:8.4-p-83ea485d1460`**
  - Image ID: `07a8ffe61fbd`
  - تمام Tagها: `dockerlab/php:8.4-development`، `dockerlab/php:8.4-imagick-redis-xdebug`، `dockerlab/php:8.4-p-83ea485d1460`
  - `org.dockerlab.base.hash`: `d342a392483b...` (منطبق با `dockerlab/php:8.4-base`)
  - `org.dockerlab.profile.hash`: `83ea485d1460f5201b39052ccf096c45385e7a36745f39a94c6b36a68a36e048`
  - `org.dockerlab.profile.name`: `development`
  - `org.dockerlab.extensions`: `imagick,redis,xdebug`
- **`dockerlab/php:8.5-p-412f8a9be471`**
  - Image ID: `df337d154bdc`
  - تمام Tagها: `dockerlab/php:8.5-development`، `dockerlab/php:8.5-imagick-redis-xdebug`، `dockerlab/php:8.5-p-412f8a9be471`
  - `org.dockerlab.base.hash`: `d002dd65c0eb...` (منطبق با `dockerlab/php:8.5-base`)
  - `org.dockerlab.profile.hash`: `412f8a9be4714f61382da6496d8bfd313468ea493036cb16283a728632e640e7`
  - `org.dockerlab.profile.name`: `development`
  - `org.dockerlab.extensions`: `imagick,redis,xdebug`

---

## 4. قرارداد نام‌گذاری Imageها (Naming Convention)

برای هر Image مدیریت‌شده سه لایه Tag وجود دارد:
1. **Base Tag:** `dockerlab/php:<ver>-base` (فقط برای Base).
2. **Canonical Content Tag:** `dockerlab/php:<ver>-p-<hash12>` (هویت اصلی و تغییرناپذیر).
3. **Friendly Alias Tags:**
   - Slug مرتب‌شده Extensionها: `dockerlab/php:<ver>-<ext1>-<ext2>...` (تا سقف ۸۰ کاراکتر)
   - نام Profile (اگر نام‌دار باشد و `base`/`custom` نباشد): `dockerlab/php:<ver>-wordpress`، `dockerlab/php:<ver>-development`، `dockerlab/php:<ver>-full`

---

## 5. ماتریس نسخه PHP و Profile

```text
PHP Version (8.3 / 8.4 / 8.5)
    ├── base              -> <ver>-base (بدون لایه Profile)
    ├── redis             -> <ver>-redis  ==  <ver>-p-<hash>
    ├── imagick / wp      -> <ver>-imagick  ==  <ver>-wordpress  ==  <ver>-p-<hash>
    ├── imagick-redis     -> <ver>-imagick-redis  ==  <ver>-p-<hash>   (ترکیب پویا)
    ├── development       -> <ver>-development  ==  <ver>-imagick-redis-xdebug  ==  <ver>-p-<hash>
    └── full (Dev Full)   -> <ver>-full  ==  <ver>-imagick-redis-soap-xdebug  ==  <ver>-p-<hash>
```

---

## 6. ماتریس Extensionهای واقعی (تست‌شده داخل کانتینرهای `--rm`)

تمام ۱۸ Image بررسی شدند و **۱۰۰٪ مطابق Manifest تعریف‌شده بودند (۰ ناهماهنگی)**:

| Profile | تعداد ماژول (8.3 / 8.4 / 8.5) | Core (۱۰ مورد) | `redis` | `imagick` | `soap` | `xdebug` |
| --- | --- | --- | --- | --- | --- | --- |
| `base` | 42 / 42 / 44 | Pass | — | — | — | — |
| `redis` | 43 / 43 / 45 | Pass | `6.4.0` | — | — | — |
| `imagick` / `wordpress` | 43 / 43 / 45 | Pass | — | `3.8.1` | — | — |
| `imagick-redis` | 44 / 44 / 46 | Pass | `6.4.0` | `3.8.1` | — | — |
| `development` | 45 / 45 / 47 | Pass | `6.4.0` | `3.8.1` | — | `3.5.3` |
| `full` | 46 / 46 / 48 | Pass | `6.4.0` | `3.8.1` | `loaded` | `3.5.3` |

*(تفاوت ۲ ماژول بیشتر در PHP 8.5 مربوط به ماژول‌های پیش‌فرض جدید هسته PHP 8.5 مثل `lexbor` و `uri` است.)*

---

## 7. قابلیت‌های Composer و PHP-FPM

- **Composer:** در تمام ۱۸ Image با نسخه **`2.11.4`** موجود و قابل اجراست.
- **PHP-CLI:** در تمام ۱۸ Image فعال است (`--entrypoint php`).
- **PHP-FPM:** در تمام ۱۸ Image با تست واقعی `php-fpm -tt` با نتیجه **`True` (موفق)** تأیید شد.
- **تنظیمات پیش‌فرض:** `display_errors` در تمام Imageها خالی (`Off`) است (ایمن برای پیش‌فرض). در Imageهای دارای Xdebug، مقدار `xdebug.mode` روی `off` تنظیم شده (`ini_get("xdebug.mode")` در CLI رشته خالی برمی‌گرداند).

---

## 8. تحلیل Imageهای تکراری و لایه‌های مشترک

- **هیچ دو Image ID متفاوت با محتوای یکسان وجود ندارد** (Deduplication دقیق کار می‌کند).
- **Alias Tagهای هم‌ID (بدون مصرف فضای اضافه):**
  - `wordpress` ≡ `imagick` ≡ `p-<hash>` (روی هر سه نسخه)
  - `development` ≡ `imagick-redis-xdebug` ≡ `p-<hash>` (روی هر سه نسخه)
  - `full` ≡ `imagick-redis-soap-xdebug` ≡ `p-<hash>` (روی هر سه نسخه)
- **اشتراک لایه‌ها (واقعی از `RootFS.Layers`):**
  - PHP 8.3: Base دارای `18` لایه؛ هر Profile دقیقاً همان `18` لایه را به اشتراک می‌گذارد + `3` لایه اختصاصی (`COPY manifests`, `COPY extensions`, `RUN install.sh`).
  - PHP 8.4: Base دارای `18` لایه؛ هر Profile دقیقاً `18` لایه مشترک + `3` لایه اختصاصی.
  - PHP 8.5: Base دارای `17` لایه (به‌خاطر built-in بودن OPcache)؛ هر Profile دقیقاً `17` لایه مشترک + `3` لایه اختصاصی.

---

## 9. تحلیل مصرف دیسک (Disk Usage)

| معیار | مقدار واقعی | توضیح |
| --- | --- | --- |
| مجموع حجم منطقی ۱۸ Image PHP | `14,549.3 MB` (`~14.2 GB`) | جمع عددی `Size` هر ۱۸ Image بدون درنظرگرفتن اشتراک لایه |
| **حجم واقعی کل ۲۱ Image روی دیسک** (`docker system df`) | **`3.167 GB`** | شامل `dockerlab/nginx:stable` (`102 MB`) + `dockerlab/apache:stable` (`97 MB`) + `httpd:2.4.72-alpine` |
| تعداد کل لایه‌های متمایز PHP | `67` لایه | **`52` لایه مشترک**، فقط **`15` لایه منحصربه‌فرد** |
| Build Cache فعلی | `4.157 GB` (`1.125 GB` قابل بازیابی) | دست‌نخورده |
| **سربار واقعی هر Profile نسبت به Base** | `redis`: **`+5.4 MB`**<br>`imagick`: **`+96.4 MB`**<br>`imagick-redis`: **`+101.8 MB`**<br>`development`: **`+105.1 MB`**<br>`full`: **`+105.6 MB`** | `libmagickwand` و کتابخانه‌های ImageMagick حدود **`96.4 MB`** را در **۴ لایه جداگانه به ازای هر نسخه PHP** تکرار می‌کنند (چون هر Profile مستقیماً از `base` ساخته می‌شود، نه از `imagick`). |

---

## 10. وابستگی Containerها

- `docker ps -a`: **۰ Container** (نه فعال، نه متوقف).
- بنابراین هیچ Imageی در حال حاضر توسط Containerی قفل نیست — اما نبود Container فعال به‌معنای منسوخ‌بودن Imageها نیست (همگی بخشی از مخزن فعال DockerLab هستند).

---

## 11. ارجاعات در Compose، اسکریپت‌ها و فایل‌های پروژه

نتیجه اسکن واقعی کل `~/DockerLab` (غیر از `documentation/`):
- `infrastructure/php/manifests/versions.json`: ارجاع به `php:8.3-fpm-bookworm`، `php:8.4-fpm-bookworm` و `php:8.5-fpm-bookworm`.
- `infrastructure/php/Dockerfile.profile`: پیش‌فرض `ARG BASE_IMAGE=dockerlab/php:8.4-base`.
- `infrastructure/nginx/scripts/test.sh`: استفاده از `dockerlab/php:8.3-base`، `8.5-base`، `8.4-full` و `8.4-{base,wordpress,redis,imagick,development,full}`.
- `infrastructure/apache/scripts/test.sh`: استفاده از `dockerlab/php:8.3-base`، `8.5-base` و `8.4-full`.
- `infrastructure/php/scripts/common.sh:439`: تولید `canonical_tag = f"{registry}:{php_version}-p-{profile_hash_short}"`.
- هیچ فایل Compose فعالی Tagهای `-p-*` را مستقیماً Hardcode نکرده است.

---

## 12. معماری سیستم Build PHP

| اسکریپت | نقش |
| --- | --- |
| `common.sh` | مرجع مرکزی Validation، پارسر YAML/JSON، محاسبه `base_hash` و `profile_hash`، تولید Tagها و بررسی وضعیت (`valid`/`stale`/`missing`) |
| `build-base.sh` | ساخت یا استفاده مجدد از `<ver>-base` |
| `build-profile.sh` | ساخت پویا/نام‌دار با Deduplication و ساخت خودکار Base در صورت نبود |
| `build-all.sh` | ساخت تمام Base Imageها (و با `--with-profiles` تمام Profileهای استاندارد) |
| `resolve-profile.sh` | Read-only — محاسبه Hash، Tagها و وضعیت بدون Build |
| `list-profiles.sh` | نمایش وضعیت محلی Profileهای `profiles/*.json` روی `8.3/8.4/8.5` |
| `list-extensions.sh` | نمایش Registry Extensionهای Core، Optional و Development |
| `inspect-image.sh` | نمایش Metadata، Label، تطابق Hash و تست زنده CLI/Composer/Modules/FPM |
| `clean.sh` | پیش‌فرض Dry Run؛ فقط با `--execute` و `--stale`/`--images` حذف امن انجام می‌دهد |

- **امکان برخورد نام (Collision):** با ۱۲ کاراکتر hex (`48 bit`) از SHA-256 عملاً ناممکن است؛ اگر `slug` از ۸۰ کاراکتر بیشتر شود خودکار فقط از `canonical_tag` استفاده می‌شود.

---

## 13. Imageهای قدیمی (Legacy) و ناشناس

- **Legacy PHP Images:** **۰ عدد** (Imageهای قدیمی `dockerlab/php:8.3..8.5` و `wordpress:php*` در پاک‌سازی قبلی با تأیید شما حذف شده‌اند).
- **Unknown / Dangling / Untagged:** **۰ عدد**.

---

## 14. امنیت و تناسب برای Production

| گروه Image | مناسب توسعه؟ | مناسب Production؟ | دلیل |
| --- | --- | --- | --- |
| `base`, `redis`, `imagick`, `wordpress`, `imagick-redis` | بله | **نسبتاً بله** (با Mount کردن `production.ini`) | بدون Xdebug، پیش‌فرض `display_errors = Off` *(توجه: `$PHPIZE_DEPS` در Base حفظ شده پس برای Prod نهایی می‌توان Stage سبک‌تر داشت)* |
| `development` | **بله** | **خیر** | دارای `xdebug 3.5.3` (با پیش‌فرض `mode=off`) |
| `full` | **بله** | **خیر** | دارای `xdebug 3.5.3` و تمام Extensionهای Optional/Dev |

---

## 15. مشکلات و ناهماهنگی‌های جزئی یافت‌شده (بدون تغییر در کد)

1. **برچسب باقی‌مانده `org.dockerlab.extensions.hash = none` روی Profileها:** از Base به ارث می‌رسد در حالی که Label واقعی Profile برابر `org.dockerlab.profile.hash` است (بی‌اثر در عملکرد، اما در `inspect` کمی گمراه‌کننده).
2. **`org.dockerlab.profile.name = custom` روی `redis`, `imagick`, `wordpress`:** چون اول به‌صورت پویا (`build-profile.sh 8.3 redis`) ساخته شده‌اند و بعداً `wordpress` به‌عنوان Alias به `imagick` وصل شده، مقدار Label برابر `custom` باقی مانده است (در معماری Content-Addressed کاملاً منطقی ولی ممکن است ظاهرش گمراه‌کننده باشد).
3. **ناهماهنگی پیشوند Label بین PHP و Web Serverها:** PHP از `org.dockerlab.*` استفاده می‌کند ولی Nginx و Apache از `com.dockerlab.*` استفاده می‌کنند (`clean.sh` هر دو را پشتیبانی می‌کند).
4. **تکرار `~96.4 MB` لایه `imagick` در ۴ Profile مختلف به ازای هر نسخه PHP:** به‌دلیل لایه‌بندی تخت (`base -> profile`)، اگر همه ۶ Profile هم‌زمان نگهداری شوند، لایه Imagick ۴ بار ذخیره می‌شود (جمعاً حدود `~1.1 GB` در ۳ نسخه PHP؛ دلیل اینکه `docker system df` برابر `3.167 GB` است).
5. **خوانش بصری شلوغ در `docker images`:** نمایش هم‌زمان ۳ Tag به ازای هر Profile (`-development`، `-imagick-redis-xdebug`، `-p-<hash12>`) خروجی `docker images` را طولانی می‌کند (۴۲ خط برای ۱۸ Image واقعی).

---

## 16. راهبرد پیشنهادی مدیریت Imageها (بدون پیاده‌سازی در این مرحله)

| نوع Tag | نگه داریم؟ | دلیل |
| --- | --- | --- |
| `<ver>-base` | **بله** | پایه تمام Profileها |
| `<ver>-<profile_name>` (`wordpress`, `development`, `full`) | **بله** | خوانا و مناسب استفاده مستقیم در Compose |
| `<ver>-p-<hash12>` | **بله (در Metadata/Label یا برای Pin دقیق)** | بهترین راه تضمین Immutable بودن و جلوگیری از Rebuild تکراری — می‌توان فقط روی Label نگه داشت تا `docker images` خلوت‌تر شود، یا به‌عنوان Tag نگه داشت برای Rollback سریع |
| `<ver>-<ext1>-<ext2>` (Slug طولانی) | **اختیاری** | برای ترکیب‌های ۲ Extension خوب است؛ برای ۴ Extension (`8.5-imagick-redis-soap-xdebug`) تکراری و شلوغ است |

### راهنمای انتخاب Image برای پروژه‌ها
- **PHP عمومی سبک:** `dockerlab/php:<ver>-base`
- **WordPress ساده:** `dockerlab/php:<ver>-wordpress`
- **WordPress / WooCommerce با Redis:** `dockerlab/php:<ver>-imagick-redis`
- **Laravel (بدون نیاز به Imagick):** `dockerlab/php:<ver>-redis`
- **توسعه همراه Debug (Xdebug):** `dockerlab/php:<ver>-development`
- **آزمایش تمام امکانات توسعه:** `dockerlab/php:<ver>-full`
- **پروژه‌های Production:** **هرگز** `development` یا `full` استفاده نشوند؛ از `base`/`redis`/`imagick`/`imagick-redis` همراه با `config/production.ini` استفاده کنید.

---

## 17. گام‌های بعدی پیشنهادی (در انتظار تأیید شما)

1. در صورت تمایل به خلوت‌کردن لیست `docker images`: می‌توانید فقط ترکیب‌های غیرضروری (مثل `imagick-redis` اگر همه پروژه‌ها روی `development` یا `wordpress` هستند) را در یک تصمیم جداگانه بررسی کنید — **فعلاً هیچ چیزی حذف نشده است.**
2. در نسخه آینده `schema_version = 2` سیستم PHP: یکسان‌سازی Labelها با `com.dockerlab.*`، اصلاح مقدار `extensions.hash` روی Profileها، و اختیاری‌کردن Slug Tagهای بسیار طولانی.
3. تأیید شما برای شروع فاز بعدی Roadmap: **زیرساخت مشترک MariaDB و Redis**.

</div>
