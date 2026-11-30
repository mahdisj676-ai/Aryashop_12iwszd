# Aryashop

A Telegram classifieds bot with manual moderation, multi-channel publishing, advertiser contact options, role-based access control, and Persian/English interface foundations.

## Project status

This repository is being initialized as an MVP foundation. It is not production-ready yet. Complete the roadmap and test with Telegram test accounts and private test channels before public deployment.

## Planned features

- Telegram-first management panel
- Manual review before publishing
- Multiple destination channels
- Advertiser contact by public username and bot-mediated relay
- Seven-day ad expiry
- Role-based permissions for owners, admins, moderators, and channel managers
- Media-aware ad submissions
- Persian and English interface
- PostgreSQL persistence and Docker deployment
- Anti-spam, scam reporting, audit logs, and privacy-conscious handling

## Security rules

- Never ask users for Telegram passwords, login codes, recovery codes, session files, or account tokens.
- Prohibit listings for stolen accounts, credentials, illicit goods, and scams.
- Keep private contact details hidden unless the advertiser explicitly chooses to publish them.
- Require moderator approval before any ad is sent to a channel.
- Store bot tokens only in environment variables; never commit .env.

## Planned structure

app/ contains handlers, services, keyboards, configuration, database access, and startup code.
migrations/ contains database migrations; tests/ contains automated tests.

## Configuration

Copy .env.example to .env and set BOT_TOKEN and DATABASE_URL. Keep .env private.

## Roadmap

1. Establish bot startup, configuration, PostgreSQL schema, and Docker deployment.
2. Implement ad submission, moderation workflow, and safe publishing.
3. Add multi-channel management, contact relay, expiry scheduler, and RBAC.
4. Add bilingual strings, audit logging, reporting, rate limits, and automated tests.
5. Review security, backups, observability, and deployment procedures before production use.

## License

License to be selected by the repository owner before public distribution.