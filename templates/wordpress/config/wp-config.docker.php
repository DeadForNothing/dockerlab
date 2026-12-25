<?php
/**
 * DockerLab Environment-Driven WordPress Configuration
 * Mounted at /var/www/wp-config.php (outside /var/www/html web root).
 * Reads all credentials and environment settings via getenv() — zero secrets in Git.
 */

$dl_env = static function (string $key, $default = '') {
    $value = getenv($key);
    return ($value === false || $value === '') ? $default : $value;
};

$dl_bool = static function (string $key, bool $default = false) use ($dl_env): bool {
    $raw = strtolower((string) $dl_env($key, $default ? 'true' : 'false'));
    return in_array($raw, ['1', 'true', 'yes', 'on'], true);
};

// Database (Shared MariaDB on dockerlab-services)
define('DB_NAME', (string) $dl_env('DB_NAME'));
define('DB_USER', (string) $dl_env('DB_USER'));
define('DB_PASSWORD', (string) $dl_env('DB_PASSWORD'));
define('DB_HOST', (string) $dl_env('DB_HOST', 'mariadb') . ':' . (string) $dl_env('DB_PORT', '3306'));
define('DB_CHARSET', 'utf8mb4');
define('DB_COLLATE', 'utf8mb4_unicode_ci');

$table_prefix = (string) $dl_env('DB_PREFIX', 'wp_');

// Authentication Unique Keys and Salts (set per project in .env)
define('AUTH_KEY',         (string) $dl_env('WP_AUTH_KEY',         'dockerlab-local-dev-auth-key-change-me'));
define('SECURE_AUTH_KEY',  (string) $dl_env('WP_SECURE_AUTH_KEY',  'dockerlab-local-dev-secure-auth-key-change-me'));
define('LOGGED_IN_KEY',    (string) $dl_env('WP_LOGGED_IN_KEY',    'dockerlab-local-dev-logged-in-key-change-me'));
define('NONCE_KEY',        (string) $dl_env('WP_NONCE_KEY',        'dockerlab-local-dev-nonce-key-change-me'));
define('AUTH_SALT',        (string) $dl_env('WP_AUTH_SALT',        'dockerlab-local-dev-auth-salt-change-me'));
define('SECURE_AUTH_SALT', (string) $dl_env('WP_SECURE_AUTH_SALT', 'dockerlab-local-dev-secure-auth-salt-change-me'));
define('LOGGED_IN_SALT',   (string) $dl_env('WP_LOGGED_IN_SALT',   'dockerlab-local-dev-logged-in-salt-change-me'));
define('NONCE_SALT',       (string) $dl_env('WP_NONCE_SALT',       'dockerlab-local-dev-nonce-salt-change-me'));

// Local URLs (port-safe)
$wp_home    = (string) $dl_env('WP_HOME', '');
$wp_siteurl = (string) $dl_env('WP_SITEURL', $wp_home);
if ($wp_home !== '') {
    define('WP_HOME', rtrim($wp_home, '/'));
}
if ($wp_siteurl !== '') {
    define('WP_SITEURL', rtrim($wp_siteurl, '/'));
}

// Filesystem writes directly as host UID:GID without FTP prompts
define('FS_METHOD', 'direct');

// Shared Redis Object Cache configuration (isolated per project via DB index & prefix)
define('WP_REDIS_HOST', (string) $dl_env('REDIS_HOST', 'redis'));
define('WP_REDIS_PORT', (int) $dl_env('REDIS_PORT', '6379'));
$redis_pass = (string) $dl_env('REDIS_PASSWORD', '');
if ($redis_pass !== '') {
    define('WP_REDIS_PASSWORD', $redis_pass);
}
define('WP_REDIS_DATABASE', (int) $dl_env('REDIS_DATABASE', '0'));
define('WP_REDIS_PREFIX', (string) $dl_env('REDIS_PREFIX', 'wp_'));

// Debugging
define('WP_DEBUG', $dl_bool('WP_DEBUG', false));
define('WP_DEBUG_LOG', $dl_bool('WP_DEBUG_LOG', true));
define('WP_DEBUG_DISPLAY', $dl_bool('WP_DEBUG_DISPLAY', false));

// Respect HTTPS when terminated by a reverse proxy
if (isset($_SERVER['HTTP_X_FORWARDED_PROTO']) && $_SERVER['HTTP_X_FORWARDED_PROTO'] === 'https') {
    $_SERVER['HTTPS'] = 'on';
}

if (!defined('ABSPATH')) {
    define('ABSPATH', __DIR__ . '/html/');
}

require_once ABSPATH . 'wp-settings.php';
