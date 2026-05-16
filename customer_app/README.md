# OrderFlow

Hackathon fullstack app for **sales** (create orders) and **warehouse** (update status). No authentication — open `/sales` or `/warehouse` directly.

## Stack

- **Next.js 15** (App Router) — UI + API in one project
- **Prisma** + **PostgreSQL** — works locally and on Zeabur

## Status workflow (forward only)

| Current   | Can move to                          |
|-----------|--------------------------------------|
| ordered   | available, backorder, cancelled      |
| backorder | available, cancelled                 |
| available | packed, cancelled                    |
| packed    | shipped, cancelled                   |
| shipped   | delivered, cancelled                 |
| delivered | returned                             |
| returned  | _(final)_                            |
| cancelled | _(final)_                            |

## Quick start

```bash
cd customer_app
cp .env.example .env
# Start Postgres (optional): docker compose up -d
npm install
npm run db:push
npm run db:seed   # optional sample data
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

- **Sales** — `/sales` — create orders, view list, open read-only detail
- **Warehouse** — `/warehouse` — filter orders, open detail, advance status

## Order fields

Customer name, email, shipping address, SKU, quantity, unit price, shipping method (Standard / Express / Overnight / Pickup).

## API

- `GET /api/orders?status=&customer=&dateFrom=&dateTo=`
- `POST /api/orders` — create (starts as `ordered`)
- `GET /api/orders/:id`
- `PATCH /api/orders/:id` — `{ "status": "packed" }` (validated transitions)

## Deploy on Zeabur

SQLite does not persist on cloud containers, so production uses **PostgreSQL**.

### 1. Push code to GitHub

Ensure your branch (e.g. `cursor/customer-app-orderflow`) is on GitHub.

### 2. Create a Zeabur project

1. Open [Zeabur Dashboard](https://zeabur.com/dashboard).
2. **New Project** → pick a region.

### 3. Add PostgreSQL

1. **Add Service** → **Template** → search **PostgreSQL** → deploy.
2. Wait until the database service is running.

### 4. Deploy the Next.js app

1. **Add Service** → **Git** → select `agent-forge-hackathon` (your repo).
2. Open the new service → **Settings** → **Root Directory** → set to `customer_app`.
3. **Settings** → **Variables** → add:

   | Name | Value |
   |------|--------|
   | `DATABASE_URL` | `${POSTGRES_CONNECTION_STRING}` |

   (Use the variable picker if available; it links to the Postgres service in the same project.)

4. Redeploy if the first build ran before the variable was set.

Zeabur runs `npm run build`, which applies the Prisma schema (`prisma db push`) then builds Next.js.

### 5. Public URL

1. Open the app service → **Networking** / **Domain**.
2. Generate a `*.zeabur.app` domain or attach your own.

### 6. Optional: seed sample orders

In the app service → **Command** (or one-off shell), run:

```bash
npm run db:seed
```

### Troubleshooting

- **Build fails on Prisma** — confirm `DATABASE_URL` is set and Postgres is in the **same project**.
- **Empty app / DB errors** — redeploy after adding `DATABASE_URL`; check build logs for `prisma db push`.
- **Wrong folder** — Root Directory must be `customer_app`, not the repo root.
