# Aryashop Deployment & Operations

## Requirements

- Docker Engine and Docker Compose plugin
- A Telegram bot created through BotFather
- The bot added as an administrator in each destination channel, with permission to post messages

## Install with the interactive dashboard

From the repository folder:

    bash setup.sh

Choose [S] Guided setup. The wizard checks Docker, asks for the bot token without echoing it, reads the numeric owner ID, creates a random database password, writes a private .env file, and can build and start the services.

The token and database credentials stay on the server. Never paste them into chat or commit .env.

## User features

- /start opens the colorful main menu.
- Create listing accepts up to 10 files: photos, videos, documents, animations, audio or voice.
- All listings enter manual review before publication.
- Users can inspect status and rejection reason under My Listings.
- Approved listings can be searched with Explore or /search KEYWORD.
- Contact advertiser and Report listing buttons are attached to approved posts.
- The Support button or /support creates an in-bot support ticket.

## Rejection reasons

1. Moderator opens the Pending ads queue.
2. Choose Reject with reason on a listing.
3. Enter a reason between 5 and 1000 characters.
4. Aryashop stores the reason and sends it to the advertiser in their selected language.
5. The advertiser can see the saved reason in My Listings. They can edit and submit a new listing; the MVP does not edit an already-submitted listing in place.

## Support tickets

1. User chooses Support from /start or sends /support.
2. User sends a text description of the issue.
3. Aryashop creates a ticket and sends a private ticket card to owners, admins and moderators who have started the bot.
4. A staff member replies to the ticket card in the bot's private chat. The first agent to reply claims the ticket.
5. Replies are relayed between the agent and user by replying to the most recent copied message.
6. Staff can close the ticket with the Close ticket button in the card or in the Support inbox.

Telegram bots cannot start private conversations. Each support staff account must first open the bot and send /start to receive tickets. The user must also have started the bot for private messages.

## Admin dashboard

- /panel or /admin opens the dashboard.
- Overview shows listings, pending reviews, published listings, reports, support tickets, users and channels.
- Pending ads allows moderators to approve or reject with a reason.
- Support inbox shows active tickets.
- Channels manages /addchannel @channel and /removechannel @channel.
- Team & roles shows the current team. Only owners can promote another admin.
- Reports and Recent ads are available from the dashboard.

## Channel setup

1. Add the bot to your channel as an administrator.
2. Grant permission to post messages and delete its own messages if you want expiry cleanup.
3. Open a private chat with the bot and send /start from each owner, moderator and support staff account.
4. As an owner or channel manager, send /addchannel @your_channel.

## Optional custom button emoji

The interface already has Unicode emoji fallbacks. Optional EMOJI_*_ID settings can be set to valid Telegram custom emoji IDs for private bot-chat buttons. Custom emoji button icons require the eligibility described in the official Telegram Bot API documentation. Leave them empty unless you have valid IDs and the bot owner is eligible.

Telegram inline buttons support the built-in primary (blue), success (green), and danger (red) styles. Ordinary bot keyboards do not provide arbitrary glass or gradient fills; a full custom glass UI would require a separately hosted Telegram Mini App.

## Mini App and API foundation

Docker Compose also starts the API on `127.0.0.1:8080` and the Mini App on `127.0.0.1:8081`. The services bind to localhost intentionally. Put an HTTPS reverse proxy in front of them: route `/` to port `8081`, and route `/api/` and `/health` to port `8080` on the same hostname. Configure the HTTPS URL as the Mini App URL in BotFather after the domain and proxy are ready.

If the Mini App uses a separate origin, set `MINI_APP_ALLOWED_ORIGINS` in `.env` to exact HTTPS origins separated by commas. Do not use a wildcard. Telegram initData is verified server-side using the bot token; the API issues a signed one-hour bearer session. Never trust a Telegram user ID supplied only by the browser.

The current Mini App is a starter shell. Listing, favorites, seller profile and category endpoints are not active yet.

## Operational notes

- The bot must remain an administrator in destination channels to publish; deleting expired posts also requires appropriate channel rights.
- The current FSM uses in-memory storage. A process restart can clear an in-progress listing, support message or rejection reason prompt.
- Run in private test channels before public use and keep regular database backups.
- The current workflow is an MVP; public launch still needs full interaction testing with real Telegram users, channel permissions and bot tokens.