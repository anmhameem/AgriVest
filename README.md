# AgriVest

Agricultural investment and farm management platform — CSE370 database project.

## Architecture

- MySQL 8.4 (Homebrew) with the original 24-table AgriVest SQL schema; XAMPP databases remain separate.
- Django 5.2 LTS, Python 3.14, mysqlclient, direct parameterized SQL via mysqlclient (no ORM).
- React 19, Vite, Tailwind CSS 4 and Lucide icons. The Vite dev proxy sends `/api/` requests to Django. Session and CSRF protection use the same origin.

## Running locally on this Mac

```sh
cd ~/Documents/Codex/2026-12-19/new-chat-5/AgriVest
brew services start mysql@8.4
./start-dev.sh
```

Open <http://127.0.0.1:5173/>. Keep the terminal running; press Ctrl+C to stop both web development servers. The MySQL service remains running separately. Server logs: `database/backend-dev.log`, `database/frontend-dev.log`.

### Demo accounts

| Role | Email |
| --- | --- |
| Farmer | farmer1@agrivest.test / farmer2@agrivest.test |
| Investor | investor1@agrivest.test / investor2@agrivest.test |
| Buyer | buyer1@agrivest.test / buyer2@agrivest.test |

Local test password for these fictional accounts: `AgriVestDemo!2026`. Do not deploy public demo credentials to production.

## Nine features

1. Farmlands, projects, resources and funding targets
2. Investment submissions and farmer decisions
3. Offers, negotiation and agreements
4. Private farmer–investor messages and read receipts
5. Farm records, expenses, progress, project status and direct sales
6. Recorded profit distributions and investor portfolio
7. Participant-only reviews
8. Project search and watchlist
9. Crop listings, stock reservation, buyer orders and recorded revenue

## Verification

```sh
.venv/bin/python backend/manage.py verify_all
cd frontend
PATH="/opt/homebrew/opt/node@24/bin:$PATH" npm run build
```

The regression checks use direct SQL, write temporary records in transactions and roll them back. Tests require the original six demo users and their seeded workflow states. Auto-increment values may advance during tests. `database/schema.sql` is the source of truth; do not run Django migrations to recreate the 24 business tables. `seed_demo` only runs on an empty database.

## Development limitations

This is a local academic demonstration, not a live payment or investment service. Profit distributions and crop payments are records, not money transfers. Signed-cookie sessions have a bounded lifetime but lack server-side individual session revocation; production would need hardened authentication, production HTTPS and shared rate limiting. The SQL schema does not identify offer senders or directly connect agreements to investments, so offers are investor-proposed and distributions require an unambiguous agreement match. An order is restricted to one farmer. Project card images use fallback illustrations until actual crop photos are added. The original `Progress_%` column is preserved by the custom MySQL cursor adapter. Neither the business APIs nor the seed/verification commands use the ORM. The SQL is in `backend/marketplace/sql_*_api.py` and `auth_api.py`, executed through `sql_db.py`.
