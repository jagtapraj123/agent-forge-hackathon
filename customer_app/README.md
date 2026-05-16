# OrderFlow

Hackathon fullstack app for **sales** (create orders) and **warehouse** (update status). No authentication — open `/sales` or `/warehouse` directly.

## Stack

- **Next.js 15** (App Router) — UI + API in one project
- **Prisma** + **SQLite** — simple local database, easy to inspect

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
