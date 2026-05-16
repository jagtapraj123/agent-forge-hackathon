# OrderFlow snapshots

## `buggy/` (default)

Frozen **broken** sales form: `CreateOrderForm` POSTs to `/api/order` instead of `/api/orders`.

Restored automatically before every `npm run dev` and `npm run start`.

```bash
npm run reset:buggy   # manual restore anytime
```

## Fixing the bug (for humans)

Edit `src/components/CreateOrderForm.tsx` and change `/api/order` → `/api/orders`.
ShadowPM patch agent should do the same. Your fix is **wiped** on the next `npm run dev` unless you update `snapshots/buggy/` too.

## Updating the frozen bug

1. Edit files under `snapshots/buggy/` (keep paths in `manifest.json`).
2. Run `npm run reset:buggy` or `npm run dev`.
