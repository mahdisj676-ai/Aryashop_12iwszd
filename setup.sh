#!/usr/bin/env bash
set -Eeuo pipefail

# Aryashop terminal dashboard
# Start from the repository folder with: bash setup.sh

RESET='\033[0m'
BOLD='\033[1m'
DIM='\033[2m'
RED='\033[31m'
GREEN='\033[32m'
YELLOW='\033[33m'
BLUE='\033[34m'
MAGENTA='\033[35m'
CYAN='\033[36m'
WHITE='\033[97m'

ENV_FILE=".env"

line() { printf "%b\n" "$CYAN━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$RESET"; }
pause_screen() { printf "\n%b" "$DIM Press ENTER to return to the dashboard...$RESET"; read -r _; }
message_ok() { printf "%b\n" "$GREEN  [OK] $1$RESET"; }
message_warn() { printf "%b\n" "$YELLOW  [!] $1$RESET"; }
message_error() { printf "%b\n" "$RED  [ERROR] $1$RESET"; }
message_info() { printf "%b\n" "$BLUE  > $1$RESET"; }

env_value() {
  local key="$1"
  [[ -f "$ENV_FILE" ]] || { printf ""; return; }
  awk -F= -v target="$key" '$1 == target { sub(/^[^=]*=/, ""); value=$0 } END { print value }' "$ENV_FILE"
}

set_env() {
  local key="$1"
  local value="$2"
  local tmp="\${ENV_FILE}.tmp"
  touch "$ENV_FILE"
  awk -F= -v target="$key" -v new_value="$value" '
    BEGIN { OFS="="; found=0 }
    $1 == target { print target, new_value; found=1; next }
    { print $0 }
    END { if (!found) print target, new_value }
  ' "$ENV_FILE" > "$tmp"
  mv "$tmp" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
}

make_secure_env() {
  touch "$ENV_FILE"
  chmod 600 "$ENV_FILE"
}

draw_header() {
  printf '\033[2J\033[H'
  printf "%b\n" "$MAGENTA╔══════════════════════════════════════════════════════════╗$RESET"
  printf "%b\n" "$MAGENTA║$BOLD$WHITE                  ARYASHOP CONTROL PANEL                  $RESET$MAGENTA║$RESET"
  printf "%b\n" "$MAGENTA║$CYAN           TELEGRAM CLASSIFIEDS • SERVER MANAGER            $RESET$MAGENTA║$RESET"
  printf "%b\n" "$MAGENTA╚══════════════════════════════════════════════════════════╝$RESET"
  printf "\n"
}

status_label() {
  if [[ "$1" == "yes" ]]; then
    printf "%b" "$GREEN● CONFIGURED$RESET"
  else
    printf "%b" "$YELLOW○ NOT SET$RESET"
  fi
}

service_status() {
  if docker_ready && docker compose ps --services --filter status=running 2>/dev/null | grep -q .; then
    printf "%b" "$GREEN● RUNNING$RESET"
  else
    printf "%b" "$YELLOW○ STOPPED$RESET"
  fi
}

render_dashboard() {
  local token owner db
  token="$(env_value BOT_TOKEN)"
  owner="$(env_value OWNER_IDS)"
  db="$(env_value POSTGRES_PASSWORD)"

  draw_header
  printf "%b\n" "$BOLD$WHITE  Welcome to Aryashop.$RESET"
  printf "%b\n" "$DIM  Interactive setup and server controls$RESET"
  line
  printf "\n%b\n" "$BOLD$CYAN  CURRENT STATUS$RESET"
  printf "  Bot token       "; status_label "$([[ -n "$token" ]] && echo yes || echo no)"; printf "\n"
  printf "  Owner IDs       "; status_label "$([[ -n "$owner" ]] && echo yes || echo no)"; printf "\n"
  printf "  Database        "; status_label "$([[ -n "$db" ]] && echo yes || echo no)"; printf "\n"
  printf "  Bot services    "; service_status; printf "\n"
  printf "\n"
  line
  printf "%b\n" "$BOLD$CYAN  CONFIGURATION$RESET"
  printf "  %b  Guided setup (recommended)\n" "$YELLOW[S]$RESET"
  printf "  %b  Bot token\n" "$BLUE[1]$RESET"
  printf "  %b  Owner IDs\n" "$BLUE[2]$RESET"
  printf "  %b  Channels\n" "$BLUE[3]$RESET"
  printf "  %b  Database\n" "$BLUE[4]$RESET"
  printf "  %b  Settings & security\n" "$BLUE[5]$RESET"
  printf "  %b  Install & start\n" "$GREEN[6]$RESET"
  printf "\n"
  line
  printf "%b\n" "$BOLD$CYAN  SERVER ACTIONS$RESET"
  printf "  %b Update   %b Restart   %b Logs   %b Uninstall   %b Quit\n" \
    "$MAGENTA[U]$RESET" "$MAGENTA[R]$RESET" "$MAGENTA[L]$RESET" "$RED[X]$RESET" "$WHITE[Q]$RESET"
  printf "\n"
}

check_project() {
  [[ -f "docker-compose.yml" && -f "Dockerfile" ]] || {
    message_error "Project files not found. Run this script inside Aryashop_12iwszd."
    return 1
  }
}

check_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    message_error "Docker is not installed."
    message_info "Install Docker Engine: https://docs.docker.com/engine/install/"
    return 1
  fi
  if ! docker compose version >/dev/null 2>&1; then
    message_error "Docker Compose plugin is missing."
    message_info "Install Compose: https://docs.docker.com/compose/install/linux/"
    return 1
  fi
  if ! docker info >/dev/null 2>&1; then
    message_error "Docker daemon is not running or current user has no permission."
    message_info "Try: sudo systemctl enable --now docker"
    return 1
  fi
  message_ok "Docker Engine and Compose are ready."
}

configure_token() {
  local token
  printf "\n%b\n" "$BOLD$CYAN  BOT TOKEN$RESET"
  printf "  Get a token from Telegram's @BotFather.\n"
  read -r -s -p "  Enter bot token (input hidden): " token
  printf "\n"
  if [[ ! "$token" =~ ^[0-9]+:[A-Za-z0-9_-]{20,}$ ]]; then
    unset token
    message_error "Token format looks invalid. Nothing was changed."
    return 1
  fi
  make_secure_env
  set_env BOT_TOKEN "$token"
  unset token
  message_ok "Bot token saved securely in .env (not displayed)."
}

configure_owners() {
  local ids
  printf "\n%b\n" "$BOLD$CYAN  OWNER IDS$RESET"
  printf "  Enter numeric Telegram user IDs. Separate multiple IDs with commas.\n"
  read -r -p "  Owner IDs: " ids
  if [[ ! "$ids" =~ ^[0-9]+(,[0-9]+)*$ ]]; then
    message_error "Invalid format. Example: 123456789,987654321"
    return 1
  fi
  make_secure_env
  set_env OWNER_IDS "$ids"
  message_ok "Owner IDs saved."
}

configure_database() {
  local password existing
  existing="$(env_value POSTGRES_PASSWORD)"
  printf "\n%b\n" "$BOLD$CYAN  DATABASE CONFIGURATION$RESET"
  if [[ -n "$existing" ]]; then
    message_ok "A database password already exists. Keeping it unchanged."
    password="$existing"
  else
    if ! command -v openssl >/dev/null 2>&1; then
      message_error "OpenSSL is required to generate a secure database password."
      return 1
    fi
    password="$(openssl rand -hex 24)"
    make_secure_env
    set_env POSTGRES_PASSWORD "$password"
    message_ok "A strong random database password has been generated."
  fi
  set_env DATABASE_URL "postgresql://aryashop:$password@db:5432/aryashop"
  unset password existing
  message_ok "Database connection settings saved."
}

guided_setup() {
  check_project || return 1
  printf "\n%b\n" "$BOLD$CYAN  GUIDED SETUP • STEP 1 OF 4$RESET"
  check_docker || return 1
  printf "\n%b\n" "$BOLD$BLUE  STEP 2 OF 4 — BOT TOKEN$RESET"
  configure_token || return 1
  printf "\n%b\n" "$BOLD$BLUE  STEP 3 OF 4 — OWNER IDS$RESET"
  configure_owners || return 1
  printf "\n%b\n" "$BOLD$BLUE  STEP 4 OF 4 — DATABASE$RESET"
  configure_database || return 1
  chmod 600 "$ENV_FILE"
  message_ok "Guided configuration completed."
  printf "\n"
  read -r -p "  Build and start Aryashop now? [Y/n]: " answer
  case "$answer" in
    n|N) message_info "Configuration saved. Choose [6] when you are ready to install."; return 0 ;;
    *) install_start ;;
  esac
}

channel_guide() {
  printf "\n%b\n" "$BOLD$CYAN  CHANNEL SETUP$RESET"
  printf "  1. Add your bot to the Telegram channel as an administrator.\n"
  printf "  2. Grant permission to post messages.\n"
  printf "  3. Open a private chat with your bot using the owner account.\n"
  printf "  4. Send this command to the bot:\n\n"
  printf "     %b/addchannel @your_channel%b\n" "$GREEN" "$RESET"
  printf "\n  Repeat the command for each destination channel.\n"
  printf "  Channel management is performed inside the Telegram bot.\n"
}

settings_screen() {
  local language expiry token owner
  token="$(env_value BOT_TOKEN)"
  owner="$(env_value OWNER_IDS)"
  language="6 language menus (Persian, English, Turkish, Arabic, German, Russian)"
  expiry="7 days (current application default)"
  printf "\n%b\n" "$BOLD$CYAN  SETTINGS & SECURITY$RESET"
  printf "  Interface       %s\n" "$language"
  printf "  Ad expiry       %s\n" "$expiry"
  printf "  Token           %s\n" "$([[ -n "$token" ]] && echo configured || echo missing)"
  printf "  Owner IDs       %s\n" "$([[ -n "$owner" ]] && echo configured || echo missing)"
  printf "\n  .env permissions are restricted to the server account (mode 600).\n"
  printf "  Never share .env, bot tokens, or database credentials.\n"
  printf "\n  Security: free Telegram contact check; no SMS OTP and no phone number stored.\n"
  printf "  Runtime: PostgreSQL + Telegram bot only (no website or Mini App).\n"
}

install_start() {
  check_project || return 1
  check_docker || return 1
  local token owners password
  token="$(env_value BOT_TOKEN)"
  owners="$(env_value OWNER_IDS)"
  password="$(env_value POSTGRES_PASSWORD)"
  if [[ -z "$token" || -z "$owners" || -z "$password" ]]; then
    message_error "Configuration incomplete. Run [S] Guided setup first."
    return 1
  fi
  printf "\n%b\n" "$BOLD$CYAN  INSTALL & START$RESET"
  docker compose config >/dev/null || {
    message_error "Docker Compose configuration is invalid."
    return 1
  }
  docker compose up -d --build --remove-orphans
  message_ok "Docker Compose start command completed."
  printf "\n"
  docker compose ps
}

show_logs() {
  check_docker || return 1
  printf "\n%b\n" "$BOLD$CYAN  LIVE LOGS • Press Ctrl+C to return$RESET"
  docker compose logs -f --tail=100 || true
}

restart_services() {
  check_docker || return 1
  docker compose restart
  message_ok "Restart command completed."
}

update_project() {
  check_docker || return 1
  if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    message_error "This folder is not a Git repository."
    return 1
  fi
  printf "\n%b\n" "$BOLD$CYAN  UPDATE ARYASHOP$RESET"
  git pull --ff-only || {
    message_error "Git update failed. Local changes may need review."
    return 1
  }
  docker compose up -d --build --remove-orphans
  message_ok "Update and rebuild completed."
}

uninstall_services() {
  check_docker || return 1
  printf "\n%b\n" "$BOLD$RED  REMOVE ARYASHOP CONTAINERS$RESET"
  message_warn "This stops and removes containers and the Compose network."
  message_warn "Your PostgreSQL named volume and .env file will be kept."
  read -r -p "  Type REMOVE to continue: " answer
  if [[ "$answer" != "REMOVE" ]]; then
    message_info "Cancelled. No changes made."
    return 0
  fi
  docker compose down
  message_ok "Containers removed. Database volume and configuration preserved."
}

main() {
  check_project || exit 1
  while true; do
    draw_header
    local token owner db
    token="$(env_value BOT_TOKEN)"
    owner="$(env_value OWNER_IDS)"
    db="$(env_value POSTGRES_PASSWORD)"
    printf "%b\n" "$BOLD$WHITE  Welcome to Aryashop.$RESET"
    printf "%b\n" "$DIM  Interactive setup and server controls$RESET"
    line
    printf "\n%b\n" "$BOLD$CYAN  CURRENT STATUS$RESET"
    printf "  Bot token       "; status_label "$([[ -n "$token" ]] && echo yes || echo no)"; printf "\n"
    printf "  Owner IDs       "; status_label "$([[ -n "$owner" ]] && echo yes || echo no)"; printf "\n"
    printf "  Database        "; status_label "$([[ -n "$db" ]] && echo yes || echo no)"; printf "\n"
    printf "  Bot services    "; service_status; printf "\n"
    printf "\n"
    line
    printf "%b\n" "$BOLD$CYAN  CONFIGURATION$RESET"
    printf "  %b  Guided setup (recommended)\n" "$YELLOW[S]$RESET"
    printf "  %b  Bot token\n" "$BLUE[1]$RESET"
    printf "  %b  Owner IDs\n" "$BLUE[2]$RESET"
    printf "  %b  Channels\n" "$BLUE[3]$RESET"
    printf "  %b  Database\n" "$BLUE[4]$RESET"
    printf "  %b  Settings & security\n" "$BLUE[5]$RESET"
    printf "  %b  Install & start\n" "$GREEN[6]$RESET"
    printf "\n"
    line
    printf "%b\n" "$BOLD$CYAN  SERVER ACTIONS$RESET"
    printf "  %b Update   %b Restart   %b Logs   %b Uninstall   %b Quit\n" \
      "$MAGENTA[U]$RESET" "$MAGENTA[R]$RESET" "$MAGENTA[L]$RESET" "$RED[X]$RESET" "$WHITE[Q]$RESET"
    printf "\n"
    printf "%b" "$BOLD$WHITE Select an option [S/1-6/U/R/L/X/Q]: $RESET"
    read -r choice
    case "$choice" in
      s|S) guided_setup; pause_screen ;;
      1) configure_token; pause_screen ;;
      2) configure_owners; pause_screen ;;
      3) channel_guide; pause_screen ;;
      4) configure_database; pause_screen ;;
      5) settings_screen; pause_screen ;;
      6) install_start; pause_screen ;;
      u|U) update_project; pause_screen ;;
      r|R) restart_services; pause_screen ;;
      l|L) show_logs; pause_screen ;;
      x|X) uninstall_services; pause_screen ;;
      q|Q) printf "%b\n" "$GREEN Goodbye.$RESET"; exit 0 ;;
      *) message_warn "Unknown option. Choose one of the keys shown in the menu."; sleep 1 ;;
    esac
  done
}

main "$@"
