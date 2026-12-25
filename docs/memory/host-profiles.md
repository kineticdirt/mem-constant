# Host profiles

mem-constant ships five host profiles. Each profile is a small YAML overlay. Apply writes `mem-constant.local.yaml` in the project and `~/.config/memconst/host.yaml` for the current user. Both files stay local. `mem-constant.local.yaml` is gitignored.

| Profile | Host | Role |
|---------|------|------|
| `potato-spine` | potato | spine |
| `windows-compute` | Windows PC | compute |
| `mac-mini-engine` | Mac Mini | engine |
| `m15-mobile` | m15 laptop | mobile |
| `cursor-cloud` | Cursor cloud agent | cloud |

The spine URL is parameterized:

```text
${MEMCONST_SPINE_URL:-http://potato:8772}
```

Set `MEMCONST_SPINE_URL` when the default host or port is wrong for the current network. The hub default is `8772`. Course stays on `8771`.

## Commands

```bash
mem-constant profile list
mem-constant profile show mac-mini-engine
mem-constant profile apply mac-mini-engine --path .
```

`profile apply` expands `${VAR:-default}` from the environment at apply time.
