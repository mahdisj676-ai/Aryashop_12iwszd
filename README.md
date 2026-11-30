# Aryashop

A colorful Telegram classifieds bot with manual moderation, multi-channel publishing, media-rich listings, role-based access, Persian/English menus, reporting, search and advertiser contact relay.

## Features

- Color-coded Telegram inline buttons (primary, success, danger)
- Persian and English user menu with language selection
- Listing submission with up to 10 photos, videos, documents, animations, audio or voice files
- Media previews sent to moderators and media preserved during channel publication
- Manual approval and rejection
- Admin dashboard for analytics, queue, channels, team roles, reports and recent listings
- Multiple destination channels
- Search approved listings and browse personal listing status
- Public username or private two-way advertiser contact relay
- Listing reports and seven-day expiry cleanup
- PostgreSQL, Docker Compose and an interactive terminal installer

## Install

From the server in the repository folder:

    bash setup.sh

Choose [S] Guided setup to configure the bot token, owner ID and database, or use the numbered options in the dashboard. See DEPLOYMENT.md for channel setup and operations.

## Configuration

The installer creates .env with mode 600 and generates a random database password. Optional EMOJI_*_ID fields accept valid Telegram custom emoji IDs for private chat buttons. Leave them blank to use the built-in Unicode emoji.

Never commit .env, bot tokens, database passwords, Telegram login codes or private credentials.

## Important Telegram UI note

Bot inline buttons support Telegram's predefined blue primary, green success, and red danger styles. Arbitrary glass/gradient button fills are not provided by the regular Bot API; those require a separately hosted Telegram Mini App.

## Project status

This is an MVP and should be tested in private channels before public launch. The FSM currently uses in-memory storage, so incomplete forms are lost on restart. Backups, full audit log, richer editing workflows and integration tests remain future work.