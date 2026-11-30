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

## Main bot features

- /start opens the colorful main menu.
- Main menu buttons: create listing, explore approved listings, my listings, language, help and rules.
- /newad begins a three-step listing submission.
- Submit up to 10 files: photos, videos, documents, animations, audio or voice.
- Every listing is sent to moderators for manual review before publication.
- Moderators can approve or reject from styled inline buttons.
- /panel or /admin opens the admin dashboard.
- Admin dashboard: overview, pending queue, channels, team and roles, reports, recent listings.
- /addchannel @channel and /removechannel @channel manage destinations.
- /setrole USER_ID moderator|admin|channel_manager|user assigns roles. Only the owner can promote another admin.
- /search KEYWORD finds approved listings.
- Advertisers can choose a public username; viewers can also contact them through the bot. Replies to the bot's inquiry message are relayed between both users.
- Viewers can report a listing; reports appear in the admin queue.
- Approved listings expire after seven days. The bot attempts to delete all recorded channel messages.

## Channel setup

1. Add the bot to your channel as an administrator.
2. Grant permission to post messages.
3. Open a private chat with the bot and send /start from each owner or moderator account so the bot can send private review notifications.
4. As an owner or channel manager, send /addchannel @your_channel.

## Optional custom button emoji

The interface already has Unicode emoji fallbacks. Optional EMOJI_*_ID settings can be set to valid Telegram custom emoji IDs for private bot-chat buttons. Custom emoji button icons require the eligibility described in the official Telegram Bot API documentation. Leave them empty unless you have valid IDs and the bot owner is eligible.

Telegram inline buttons support the built-in primary (blue), success (green), and danger (red) styles. Ordinary bot keyboards do not provide arbitrary glass or gradient fills; a full custom glass UI would require a separately hosted Telegram Mini App.

## Operational notes

- The bot must remain an administrator in destination channels to publish; deleting expired posts also requires appropriate channel rights.
- Telegram bots cannot start a private conversation with a user. Users must open the bot and send /start before private notifications or advertiser relay can work.
- The current review workflow is an MVP. Test in private channels before public use and keep regular database backups.
- FSM conversations currently use in-memory storage. An application restart can reset an unfinished listing submission.
- The current role system has owner, admin, moderator and channel manager roles; permissions are enforced separately for moderation, channel management and role assignment.