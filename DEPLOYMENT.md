# Deployment guide

## 1. Prepare Telegram

1. Create a bot with BotFather and copy its token.
2. Open the bot and send /start from the owner account so it can notify you about submitted ads.
3. Add the bot to each destination channel as an administrator with permission to post messages.

## 2. Configure environment

Copy .env.example to .env.

Set:
- BOT_TOKEN to the token from BotFather.
- OWNER_IDS to the Telegram numeric user ID of the primary owner. Multiple IDs may be comma-separated.
- POSTGRES_PASSWORD to a long, unique database password.
- Use the same password in DATABASE_URL.

Do not commit .env or share the bot token. Rotate any token or password that has been exposed.

## 3. Start

Run:

    docker compose up --build -d

Check logs:

    docker compose logs -f bot

## 4. Configure channels and roles

From the owner account in the bot:
- /start
- /addchannel @your_channel
- /setrole TELEGRAM_USER_ID moderator
- /setrole TELEGRAM_USER_ID admin
- /setrole TELEGRAM_USER_ID channel_manager

Moderators and admins can review ads. Owners, admins, and channel managers can add destination channels. Only owners can assign roles.

## 5. User workflow

- /newad starts an ad submission.
- A user submits text, optionally one photo or one video, then an optional public @username.
- Every ad enters the pending queue.
- A moderator or admin approves or rejects it.
- Approved ads are sent to active destination channels.
- Approved ads expire after seven days; the expiry worker attempts to delete all bot-published messages.
- A viewer can contact the advertiser with /contact AD_ID message. This works only if the advertiser previously started the bot.

## Current MVP limitations

- The interface is currently Persian-first; English localization is not complete.
- A submission supports one photo or one video, not media albums or every Telegram attachment type.
- The ad editor, channel removal UI, reports, audit dashboard, Redis-backed FSM, backups, and full automated integration tests are not implemented.
- If the bot loses delete-message rights in a channel, expiry cleanup cannot remove that channel post.
- Review and deployment in a private test environment are required before public use.


## Interactive colored installer

From the project directory, run:

    bash setup.sh

The wizard checks Docker, securely asks for the bot token and owner ID, generates a database password, writes a private .env, builds the containers, and displays service status. The bot token is entered in the server terminal and should never be pasted into a chat.


## Telegram UI customization

The bot uses Telegram's supported button styles: blue primary, green success, and red danger. Telegram does not expose arbitrary glass or gradient fills to ordinary bot inline keyboards. Optional `EMOJI_*_ID` values may be set to valid custom emoji IDs if the bot owner meets Telegram's eligibility requirements; otherwise built-in Unicode emoji are used.
