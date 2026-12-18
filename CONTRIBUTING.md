# Contributing

The guide stays general; knowledge about specific hardware, versions and failures goes into
**experiences**. Most contributions are experiences.

## What goes where

| You have… | Put it in |
|---|---|
| a step that applies to most setups | `guide/NN-*.md` (follow [templates/step.md](templates/step.md)) |
| something that happened on your hardware/versions: a failure, a fix, a measurement | a new `experiences/EXP-NNNN-*.md` |
| the same result as an existing experience on another machine | a line under its **Confirmations** |
| a different result from an existing experience | a new experience with `contradicts: [EXP-…]` |
| a better fix that replaces an old one | a new experience; set `superseded_by` on the old one |
| a config or script an experience uses | `reference/` (anonymised), linked from the experience |
| a different backend for a whole step (ZFS instead of LVM, another distro) | a clearly marked branch inside the step ("LVM:" / "ZFS:"); backend quirks still go into experiences |

Never delete an experience or edit away its history. Mark it `status: superseded` instead.

## Adding an experience

1. Copy [templates/experience.md](templates/experience.md) to
   `experiences/EXP-NNNN-short-slug.md`, with the next free number. If two contributions pick the
   same number, the one merged later renumbers (file name, `id`, links); `tools/check.py` reports
   duplicates.
2. Fill in the front matter:

   | Field | Rules |
   |---|---|
   | `id` | `EXP-NNNN`, same as the file name |
   | `title` | one line: what happened, on what |
   | `steps` | guide step numbers it belongs to, e.g. `[04, 07]` |
   | `tags` | lowercase; hardware as `pci:vvvv:dddd` / `usb:vvvv:pppp`, plus model, driver, OS, tool names |
   | `environment` | the versions that matter: kernel, Incus, QEMU, host OS, guest OS/build, driver |
   | `status` | `fixed` (cause known, fix works), `workaround` (works, cause unclear or ugly), `unresolved`, `superseded`, `info` (a fact, nothing to fix) |
   | `confidence` | `reproduced` (seen 2+ times or by 2+ people) or `observed-once` |
   | `applies_if` | a condition an agent can check on a machine, ideally a command and expected output |
   | `author` | a handle, not a real name or email, unless you want it public |
   | `date` | first seen, `YYYY-MM-DD` |
   | `contradicts`, `superseded_by` | optional lists of IDs |

3. Fill in the body: **Symptom** (exact error text, so it can be searched), **Cause**,
   **Fix / workaround**, **Evidence**, **Caveats**, **Open**, **Confirmations**.
4. Add a one-line entry to the **Known experiences** list of each step in `steps`.
5. Run `python3 tools/check.py`. It validates the front matter and links and rebuilds
   `experiences/INDEX.md`.

## Confirming an experience

Append to its **Confirmations** section:

```
- YYYY-MM-DD, <handle>: confirmed on <hardware>, <kernel>, <incus>, <guest build>. <one line of evidence>
```

With two or more confirmations (or your own second reproduction), change `confidence` to
`reproduced`.

## Evidence standards

- Exact error messages and log lines, trimmed to what matters.
- Versions of everything involved.
- What was changed, one change at a time, and what happened after each.
- What was *not* tested.
- Long logs go to `reference/diagnostics/` or a linked file, not inline.

## Anonymisation checklist

Before submitting, remove or replace with placeholders (`<user>`, `<host>`, `<lan-ip>`,
`<vm-ip>`, `<serial>`):

- usernames and home paths, hostnames, Windows computer names and account SIDs;
- IP addresses, MAC addresses, Wi-Fi names and keys;
- device serial numbers, disk serials and UUIDs;
- emails, real names, tokens, passwords, licence keys;
- links to your own private repositories or dashboards.

Keep PCI/USB vendor and device IDs, models, versions and error texts: they are what makes an
experience findable. Quick check:

```
grep -rnE '[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}|S-1-5-21|/home/[a-z]|@[a-z0-9-]+\.[a-z]' experiences reference
```

## Submitting

If the repository has a remote: branch, commit, pull request. Describe the machine in the PR,
and mention which experiences you added or confirmed. Without a remote: send the new files.
