# Spine hub

The potato spine hub is a stdlib HTTP and SQLite WAL service.

Bind addresses are `127.0.0.1` and the Tailscale IPv4 address when `tailscale ip -4` returns a `100.x` address. The hub refuses `0.0.0.0`.

Auth uses `MEMCONST_AUTH_TOKEN` from the environment, or a mode-600 file at `~/.config/memconst/auth.token`. Tokens stay out of git.

Routes: `/health`, `/memories`, `/carryover`, `/claims`, `/handoffs`.

Transports:

- `tailnet_http`: HTTP client to `MEMCONST_SPINE_URL`
- `local_spool`: offline SQLite outbox with `(id, revision)` replay
- `infranet_overlay`: stdlib seam. Live I2P SAM client code is not in this repo. The live I2P client stays optional. Tests use `MockSAMBroker`.

Default documented port is `8771`. If another live service already holds that port, do not stop it.
