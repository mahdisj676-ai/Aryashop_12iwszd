# Aryashop

A Telegram-first classifieds bot with manual moderation, multi-channel publishing, media-rich listings, support tickets, category browsing and owner-controlled security.

## Bot features

- Six-language main menu and category labels: Persian, English, Turkish, Arabic, German and Russian.
- Listing submission with up to 10 photos, videos, documents, animations, audio or voice files.
- Mandatory category selection: electronics, vehicles, property, services, gaming or other.
- Every submitted listing enters manual review before publication.
- Moderators can approve or reject listings with a reason delivered to the advertiser.
- Search approved listings, browse by category, save favourites and view public seller profiles.
- Advertisers can bump their own approved listing once every 24 hours.
- Staff can mark an approved listing as featured for 24 hours using `/feature AD_ID`.
- Contact an advertiser through their Telegram username (automatically taken from the account) or via the private bot relay.
- Report listings and send support tickets through the bot.
- Seven-day listing expiry and multi-channel publishing.
- Admin dashboard with moderation, support, reports, user activity and advanced seven-day analytics.
- Owner-only account controls: `/ban USER_ID` and `/unban USER_ID`.

## Free Telegram account check

The bot asks each user to share their own Telegram contact through Telegram's native **Share my phone number** button. Aryashop checks that Telegram's `contact.user_id` matches the sender's Telegram user ID.

The bot stores only a verification timestamp. It does not store the phone number, send an SMS, or use a paid OTP provider.

**Important limitation:** this is a check that the shared contact belongs to the current Telegram account. It does not prove that the number is a physical SIM or identify every virtual-number account. Telegram accounts registered with virtual numbers may still pass this free check.

## Listing safety and anti-spam

- Users cannot type another person's username as the public contact. The ad uses only the username Telegram reports for the account submitting it; when no username exists, users can contact through the bot relay.
- Clear abusive phrases and credential/login-code requests are filtered before an ad proceeds.
- The database serializes each account's submission, limits it to three listings per hour, and blocks identical text from the same account for 24 hours.
- Owners can block and unblock accounts.
- Phone numbers are not written to the activity log or stored for verification.

Profanity filters cannot recognize every spelling or context. Manual moderator review remains enabled for all listings.

## Installation and update

Requirements: Docker Engine, Docker Compose plugin, a Telegram bot token and the numeric Telegram user ID of the owner.

On the server, from the repository folder:

    bash setup.sh

Choose **[S] Guided setup** to configure the bot token, owner ID and database password, or **[6] Install & start** after configuration.

To update an existing server after pulling the latest `main` branch:

    git pull --ff-only
    docker compose up -d --build --remove-orphans

The active Compose stack contains only the PostgreSQL database and Telegram bot. The old API and Mini App source directories may still exist in the repository, but they are not built or started by Docker Compose.

## Support and moderation

- Users choose Support from the main menu or send `/support`.
- Staff open the Admin dashboard and choose Support inbox.
- Staff reply to a ticket card in the bot's private chat. The first agent to reply claims it; replies are relayed between the agent and user.
- When rejecting a listing, moderators must enter a reason. Aryashop saves it and sends it to the advertiser.
- The bot must have been started by staff and users to deliver private notifications.

## Configuration and secrets

The installer creates `.env` with file mode `600` and generates a random database password. Never commit `.env`, bot tokens, database passwords, Telegram login codes or private credentials. Enter secrets only on the server.

## Privacy and account activity

The owner-only profile and activity log store Telegram account ID, public username, display name, Telegram language and event metadata. Message bodies, captions, uploaded file contents and phone numbers are not copied into the activity log. Listing and support-ticket text are stored to provide the marketplace service. Phone verification stores only a timestamp.

Use `/user USER_ID` or `/user @username` to look up a profile. For accounts that existed before activity tracking was deployed, historical starts and older activity events cannot be reconstructed.

## Operations

- `/start`: open the main menu (users must complete the free contact check on first use).
- `/favorites`: view saved listings.
- `/panel` or `/admin`: open the staff dashboard.
- `/feature AD_ID`: mark an approved ad as featured for 24 hours (staff only).
- `/ban USER_ID` and `/unban USER_ID`: block or restore a user (primary owner only).
- The bot must be an administrator in destination channels with permission to post.
- Keep regular PostgreSQL backups and test with private channels before public launch.
- The current FSM uses in-memory storage. An in-progress listing or support flow may be lost if the bot restarts.
