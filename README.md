# Aryashop

A colorful Telegram classifieds bot with manual moderation, multi-channel publishing, media-rich listings, role-based access, Persian/English menus, reports, support tickets, search and advertiser contact relay.

## Features

- Color-coded Telegram inline buttons (primary, success, danger)
- Persian, English, Turkish, Arabic, German and Russian localized main menu and language selection
- FastAPI backend for Telegram Mini App with HMAC-verified Telegram initData and short-lived API sessions
- Initial TypeScript/Vite Mini App shell
- Listing submission with up to 10 photos, videos, documents, animations, audio or voice files
- Media previews sent to moderators and media preserved during channel publication
- Manual approval and rejection with a required reason sent to the advertiser
- Rejection reasons are retained and shown in My Listings
- In-bot support tickets, agent inbox, ticket claiming, two-way replies and ticket closure
- Admin dashboard for analytics, moderation queue, channels, team roles, reports, support inbox and recent listings
- Owner-only user directory with Telegram profile metadata, first-start/last-seen dates, activity counts and listing history
- Categorized private-chat activity log; new-user starts and new-listing account summaries are sent to primary owners
- Multiple destination channels
- Search approved listings and browse personal listing status
- Public username or private two-way advertiser contact relay
- Listing reports and seven-day expiry cleanup
- PostgreSQL, Docker Compose and an interactive terminal installer

## Install

From the server in the repository folder:

    bash setup.sh

Choose [S] Guided setup to configure the bot token, owner ID and database, or use the numbered options in the dashboard. See DEPLOYMENT.md for channel setup and operations.

## Support and moderation workflow

- Users open Support from the main menu or send /support to create a ticket.
- Support staff open the Admin dashboard and choose Support inbox.
- Staff reply directly to the ticket card in the bot's private chat. The first agent to reply claims the ticket; subsequent replies are relayed both ways.
- Staff can close tickets from the ticket action button.
- When rejecting a listing, moderators must provide a 5–1000 character reason. The reason is saved and sent to the advertiser; it is also visible under My Listings.
- Users need to start the bot before they can receive private ticket notifications or rejection notices.

## Configuration

The installer creates .env with mode 600 and generates a random database password. Optional EMOJI_*_ID fields accept valid Telegram custom emoji IDs for private chat buttons. Leave them blank to use the built-in Unicode emoji.

Never commit .env, bot tokens, database passwords, Telegram login codes or private credentials.

## Telegram UI note

Bot inline buttons support Telegram's predefined blue primary, green success, and red danger styles. Arbitrary glass/gradient fills are not provided by the regular Bot API; those require a separately hosted Telegram Mini App.

## Owner-only user records and activity log

Only IDs configured in `OWNER_IDS` can open the user directory, full user profiles and activity history. The directory stores Telegram-provided account metadata (user ID, public username, display name and Telegram language), first-seen/first-Start dates, last activity, Start count, interaction count and listing history.

Private-chat events are categorized by command, menu action, callback route and message type. Message text, captions, uploaded file contents and phone numbers are not copied into the activity log. Listing text and any public contact explicitly supplied for an advertisement remain stored as part of that listing. Owners receive a notice for a user's first /start and each newly submitted listing. Use `/user USER_ID` or `/user @username` to look up a profile. For accounts that existed before this update, first-seen dates are backfilled from the existing user record; historical /start dates and old activity events cannot be reconstructed, so Start and interaction counters begin accumulating after this tracking update is deployed.

## Mini App and API foundation

Docker Compose starts the API on `127.0.0.1:8080` and the static Mini App on `127.0.0.1:8081`. Both bind to localhost intentionally; expose them through an HTTPS reverse proxy. On one HTTPS hostname, route normal web traffic (`/`) to port `8081`, and route `/api/` plus `/health` to port `8080`. Configure the HTTPS Mini App URL in BotFather after the reverse proxy and domain are ready. If frontend and API use different origins, set `MINI_APP_ALLOWED_ORIGINS` to exact HTTPS origins, comma-separated.

The API verifies raw `Telegram.WebApp.initData` with the bot token, rejects data older than 24 hours, and issues a signed one-hour bearer session. The Mini App is currently a starter shell: listing search, favorites, seller profiles and category endpoints are not enabled yet.

The first multilingual phase localizes the main menu, language picker, welcome/help text and Telegram command descriptions. Remaining ad, support and staff workflow strings still need translation before all six languages are complete end-to-end.

## Project status

This is an MVP and should be tested in private channels before public launch. FSM currently uses in-memory storage, so unfinished listing, support or rejection conversations are lost if the bot restarts mid-flow. Backups, full audit log, richer editing workflows and end-to-end Telegram integration tests remain future work.