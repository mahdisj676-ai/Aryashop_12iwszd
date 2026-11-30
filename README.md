# Aryashop

A colorful Telegram classifieds bot with manual moderation, multi-channel publishing, media-rich listings, role-based access, Persian/English menus, reports, support tickets, search and advertiser contact relay.

## Features

- Color-coded Telegram inline buttons (primary, success, danger)
- Persian and English user menu with language selection
- Listing submission with up to 10 photos, videos, documents, animations, audio or voice files
- Media previews sent to moderators and media preserved during channel publication
- Manual approval and rejection with a required reason sent to the advertiser
- Rejection reasons are retained and shown in My Listings
- In-bot support tickets, agent inbox, ticket claiming, two-way replies and ticket closure
- Admin dashboard for analytics, moderation queue, channels, team roles, reports, support inbox and recent listings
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

## Project status

This is an MVP and should be tested in private channels before public launch. FSM currently uses in-memory storage, so unfinished listing, support or rejection conversations are lost if the bot restarts mid-flow. Backups, full audit log, richer editing workflows and end-to-end Telegram integration tests remain future work.