#!/usr/bin/env bash
set -Eeuo pipefail

# Aryashop interactive setup wizard (run with: bash setup.sh)

RESET='\033[0m'
BOLD='\033[1m'
RED='\033[31m'
GREEN='\033[32m'
YELLOW='\033[33m'
BLUE='\033[34m'
MAGENTA='\033[35m'
CYAN='\033[36m'

banner() {
  clear 2>/dev/null || true
  printf "\${BOLD}\${MAGENTA}\n"
  printf "  ╔══════════════════════════════════════════════╗\n"
  printf "  ║              ARYASHOP INSTALLER              ║\n"
  printf "  ║          Telegram Ads Bot • Setup Wizard     ║\n"
  printf "  ╚══════════════════════════════════════════════╝\n"
  printf "\${RESET}\n"
}

step() {
  printf "\n\${BOLD}\${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\${RESET}\n"
  printf "\${BOLD}\${BLUE}  STEP %s/5  \${RESET}\${BOLD}%s\${RESET}\n" "$1" "$2"
  printf "\${BOLD}\${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\${RESET}\n"
}

ok()   { printf "\${GREEN}  ✔ %s\${RESET}\n" "$1"; }
warn() { printf "\${YELLOW}  ! %s\${RESET}\n" "$1"; }
fail() { printf "\${RED}  ✖ %s\${RESET}\n" "$1" >&2; }
info() { printf "\${BLUE}  ➜ %s\${RESET}\n" "$1"; }

pause_enter() {
  printf "\n\${YELLOW}برای رفتن به مرحله بعد Enter بزن...\${RESET}"
  read -r _
}

die() {
  fail "$1"
  exit 1
}

banner
printf "\${BOLD}این نصب‌کننده تنظیمات را روی همین سرور انجام می‌دهد.\${RESET}\n"
printf "توکن ربات فقط در ترمینال وارد می‌شود و در این چت ارسال نمی‌شود.\n"

step 1 "بررسی سرور و پیش‌نیازها"
if [[ ! -f "docker-compose.yml" || ! -f "Dockerfile" ]]; then
  die "فایل‌های پروژه پیدا نشدند. اول وارد پوشه Aryashop_12iwszd شو."
fi
ok "پوشه پروژه شناسایی شد."

if ! command -v docker >/dev/null 2>&1; then
  fail "Docker نصب نیست."
  info "روی Ubuntu/Debian ابتدا Docker و افزونه Docker Compose را نصب کن، سپس دوباره bash setup.sh را اجرا کن."
  info "راهنمای رسمی: https://docs.docker.com/engine/install/"
  exit 1
fi
ok "Docker نصب است."

if ! docker compose version >/dev/null 2>&1; then
  fail "Docker Compose plugin در دسترس نیست."
  info "افزونه Docker Compose را نصب کن و دوباره bash setup.sh را اجرا کن."
  info "راهنمای رسمی: https://docs.docker.com/compose/install/linux/"
  exit 1
fi
ok "Docker Compose آماده است."

if ! docker info >/dev/null 2>&1; then
  fail "سرویس Docker در دسترس نیست یا دسترسی کافی نداری."
  info "روی سرور لینوکسی اجرا کن: systemctl enable --now docker"
  exit 1
fi
ok "سرویس Docker فعال است."
pause_enter

step 2 "دریافت اطلاعات ربات"
printf "\${YELLOW}توکن BotFather را وارد کن (هنگام تایپ نمایش داده نمی‌شود):\${RESET}\n"
read -r -s -p "  BOT_TOKEN: " BOT_TOKEN
printf "\n"
[[ -n "$BOT_TOKEN" ]] || die "توکن خالی است."
[[ "$BOT_TOKEN" =~ ^[0-9]+:[A-Za-z0-9_-]{20,}$ ]] || die "فرمت توکن درست به نظر نمی‌رسد؛ توکن BotFather را بررسی کن."
ok "فرمت توکن بررسی شد."

while true; do
  read -r -p "  آیدی عددی مالک (برای چند مالک با کاما جدا کن): " OWNER_IDS
  if [[ "$OWNER_IDS" =~ ^[0-9]+(,[0-9]+)*$ ]]; then
    break
  fi
  warn "فقط آیدی عددی وارد کن؛ نمونه: 123456789 یا 123456789,987654321"
done
ok "آیدی مالک دریافت شد."
pause_enter

step 3 "ساخت رمز امن دیتابیس"
if ! command -v openssl >/dev/null 2>&1; then
  die "openssl نصب نیست. آن را نصب کن و دوباره نصب‌کننده را اجرا کن."
fi
POSTGRES_PASSWORD="$(openssl rand -hex 24)"
DATABASE_URL="postgresql://aryashop:\${POSTGRES_PASSWORD}@db:5432/aryashop"
ok "رمز دیتابیس به‌صورت تصادفی ساخته شد."

if [[ -f ".env" ]]; then
  BACKUP_FILE=".env.backup.$(date +%Y%m%d-%H%M%S)"
  cp .env "$BACKUP_FILE"
  chmod 600 "$BACKUP_FILE"
  warn "نسخه قبلی .env در $BACKUP_FILE پشتیبان‌گیری شد."
fi

umask 077
{
  printf 'BOT_TOKEN=%s\n' "$BOT_TOKEN"
  printf 'POSTGRES_PASSWORD=%s\n' "$POSTGRES_PASSWORD"
  printf 'DATABASE_URL=%s\n' "$DATABASE_URL"
  printf 'OWNER_IDS=%s\n' "$OWNER_IDS"
} > .env
chmod 600 .env
unset BOT_TOKEN POSTGRES_PASSWORD DATABASE_URL
ok "فایل .env ساخته شد و دسترسی آن محدود شد."
pause_enter

step 4 "آماده‌سازی و اجرای سرویس‌ها"
info "بررسی تنظیمات Docker Compose..."
docker compose config >/dev/null || die "تنظیمات Docker Compose معتبر نیستند؛ فایل .env را بررسی کن."
ok "تنظیمات معتبر هستند."

info "ساخت تصویر و روشن کردن ربات و دیتابیس..."
docker compose up -d --build
ok "فرمان اجرای سرویس‌ها با موفقیت انجام شد."
pause_enter

step 5 "بررسی وضعیت نهایی"
printf "\${BOLD}وضعیت سرویس‌ها:\${RESET}\n"
docker compose ps
printf "\n\${BOLD}آخرین گزارش ربات:\${RESET}\n"
docker compose logs --tail=25 bot || true

printf "\n\${BOLD}\${GREEN}╔══════════════════════════════════════════════╗\n"
printf "║           نصب اولیه Aryashop تمام شد        ║\n"
printf "╚══════════════════════════════════════════════╝\${RESET}\n"
info "برای مشاهده گزارش زنده: docker compose logs -f bot"
info "برای خاموش کردن: docker compose down"
warn "اگر ربات خطای توکن یا دیتابیس داد، گزارش بالا را بررسی کن؛ توکن را در چت نفرست."
warn "مالک باید یک‌بار ربات را در تلگرام Start کند تا بات بتواند پیام‌های مدیریتی را ارسال کند."
