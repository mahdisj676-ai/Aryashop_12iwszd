# Aryashop Deployment & Operations

## Requirements

- Docker Engine and Docker Compose plugin
- A Telegram bot created through BotFather
- The bot added as an administrator in each destination channel, with permission to post messages
- A numeric Telegram user ID for the primary owner

## Install or update

From the repository folder on the server:

    bash setup.sh

Choose **[S] Guided setup** for the first installation. The wizard checks Docker, asks for the bot token without echoing it, reads the numeric owner ID, creates a random database password and writes a private `.env` file.

After changing code or pulling a new release:

    git pull --ff-only
    docker compose up -d --build --remove-orphans

The active Docker Compose stack contains only PostgreSQL and the Telegram bot. It does not start a website, API service or Telegram Mini App. Older source folders related to the previous web/Mini App experiment are not part of the active deployment.

Never paste bot tokens or database credentials into chat or commit `.env`.

## Free Telegram contact check

1. A user opens the bot in a private chat.
2. Aryashop asks the user to tap the Telegram **Share my phone number** button.
3. The bot accepts the contact only when Telegram supplies a `contact.user_id` matching the sender's Telegram user ID.
4. The database stores only `phone_verified_at`; the phone number itself is not saved.

This feature uses Telegram's native contact-sharing button and does not send SMS or require a paid OTP service.

**Limitation:** matching Telegram's contact to the sender does not prove the number is a physical SIM. Users with Telegram accounts registered using virtual numbers may still pass. The free Telegram flow cannot reliably detect or ban every virtual number.

## User features

- `/start` opens the main menu.
- Users can browse approved ads by category, search listings and save favourites.
- Create listing accepts up to 10 photos, videos, documents, animations, audio or voice files.
- A category is required for each new listing: electronics, vehicles, property, services, gaming or other.
- Every listing enters manual review before publication.
- Users can inspect listing statuses and moderator rejection reasons under My Listings.
- Users can contact advertisers using the username associated with the submitting Telegram account or use the private relay.
- Users can open a support ticket or report an approved listing.
- Advertisers can bump their own approved listing once per 24 hours.
- Listings expire after seven days.

## Listing safety and anti-spam

- The contact field is not free-form. Aryashop uses the submitting account's Telegram username, or the internal bot relay when there is no username.
- The listing form filters clear abusive phrases and requests for passwords or login credentials.
- A database-level per-user lock serializes concurrent submissions.
- Each account can create at most three listings per hour.
- Identical listing text from the same account is blocked for 24 hours.
- Primary owners can block or restore accounts with `/ban USER_ID` and `/unban USER_ID`.
- Profanity filters cannot catch every spelling or context, so moderator approval remains required.

## Moderation and support

1. Moderators open Pending ads in the Admin dashboard.
2. They approve or reject a listing.
3. A rejection requires a reason, which is saved and sent to the advertiser.
4. Staff use Support inbox to claim tickets and reply to users.
5. Private notifications can only be delivered after the recipient has started the bot.

## Admin dashboard

- `/panel` or `/admin` opens the dashboard.
- Overview shows listing totals, pending reviews, published listings, reports, support tickets, users and channels.
- Advanced analytics shows activity and listing totals for the last seven days, plus favorites, featured ads and open reports.
- Pending ads, support inbox, channels, team roles, reports and recent ads are available from the dashboard.
- `/feature AD_ID` makes an approved listing featured for 24 hours (staff only).
- `/user USER_ID` or `/user @username` opens an owner-only user profile.

## Channel setup

1. Add the bot to each Telegram channel as an administrator.
2. Grant permission to publish messages. Grant permission to delete its own posts if you want expiry cleanup.
3. Open a private chat with the bot and send `/start` from each owner, moderator and support staff account.
4. As an owner or channel manager, send `/addchannel @your_channel`.
5. Repeat for each destination channel.

## Secrets and backups

- The installer creates `.env` with file mode `600` and generates a random PostgreSQL password.
- Never commit `.env`, bot tokens, database passwords, Telegram login codes or private credentials.
- Keep regular backups of the PostgreSQL named volume.
- Test with private channels before public use.

## Operational notes

- Telegram bots cannot initiate private conversations; recipients must start the bot first.
- The current FSM uses in-memory storage. A process restart may clear an in-progress listing, support or rejection flow.
- Use `docker compose logs -f bot` to inspect bot logs.
