# Claims — why the `host:` line carries a boot id

Read this when a claim's freshness surprises you, or when this host prints no
boot id.

`scripts/claim.js status` reports a claim fresh from this host only when the
claim is live and its `host:` line carries a boot id and equals the line
`scripts/claim.js line` writes on this host. The name alone cannot tell machines
apart: cloud sessions all print the same short hostname (`vm`), each on its own
kernel with its own boot id, so two of them never match, while a machine that
persists matches its own earlier runs until a reboot ends them.

`claim.js line` takes the boot id from `/proc/sys/kernel/random/boot_id` on
Linux or `sysctl -n kern.bootsessionuuid` on macOS. A host where neither reads
writes `host: <name>` alone, and such a line — or one written before the boot id
was recorded — is never fresh from this host: it may be live, but it cannot be
shown to be this machine's.
