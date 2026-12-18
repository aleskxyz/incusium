# Rules for AI agents replaying this guide

You are setting up someone's machine following [guide/](guide/00-overview.md). The person is
the operator: they approve risky actions and do the physical ones (BIOS, cables, replugging).

## 0. Work over SSH only

Run everything over SSH from the operator's other machine. Never rely on the host's own console, a
second monitor, another GPU or a spare keyboard: when the VM or the desktop container takes the display
GPU and the input devices, they are gone from the host. Before step 01, confirm with the operator that
SSH works and what to build (guide/00-overview.md, "What to build"); skip the parts they don't want.
Run long or risky jobs detached (`systemd-run --unit=<name> …`) so a dropped SSH session doesn't kill them,
and network changes with an automatic rollback. Give `incus` commands in scripts an empty stdin
(`</dev/null`): some `create` commands wait for YAML on a stdin that isn't a terminal
([EXP-0052](experiences/EXP-0052-incus-create-commands-read-stdin-hang-in-agent-shells.md)).

## 1. Collect facts before changing anything

Run the read-only fact sheet in [guide/00-overview.md](guide/00-overview.md#fact-sheet) and keep
its output. Fill in the variables table from it. Do not guess PCI addresses, USB IDs or storage names
(pool, VG/thin pool or ZFS dataset): read them.

## 2. Before every step: match experiences

1. Read the step's **Known experiences** list.
2. Search [experiences/INDEX.md](experiences/INDEX.md) for your hardware IDs
   (e.g. `8086:56a6`, `usb:8087:0029`), driver names, OS versions and any error text you see.
3. For each match, read the file and evaluate its `applies_if` on this machine.
4. Tell the operator which experiences you will apply, which you skip, and why.
   An experience with `confidence: observed-once` is a lead, not a rule. So is a `reproduced` one
   whose `environment` differs from this machine in what matters (GPU vendor/model, kernel major,
   Incus/QEMU major, guest build): say which differences you see.
5. **No match** is normal on other hardware: follow the generic step, run its Verify section with
   extra care (for GPUs: the second VM start without a host reboot), and record what you find.

Experiences never override the operator. If an experience contradicts what you observe,
trust the observation and record a new experience.

## 3. Ask before anything destructive or hard to undo

Always get explicit approval first for:

- partitioning, deleting or resizing partitions, volumes or pools; moving volumes;
- removing drivers or packages from the host or the guest;
- PCI resets by hand (`echo 1 > …/reset`): **on some hardware this freezes the host**
  (see the experiences for step 04);
- snapshot restores (they also revert the instance's config, see step 12);
- changes outside what was asked (e.g. extra guards, renamed scripts, "improvements").

Take an Incus snapshot after step 03's install (`clean-install`, its item 5), before step 04's driver
work (`pre-gpu-driver`, its item 5) and before step 11; say each snapshot's name.
Items marked **(approval)** in a step always need the operator's OK.

## 4. Work carefully on a live system

- One change at a time when debugging; record what changed and the result.
- Keep backups of every file you edit (`file.before-<what>`), and say where they are.
- `pkill -f` / `pgrep -f` match their own command line when the pattern is in it:
  use `pgrep -x`, `ps -o comm`, or a PID (see EXP-0029).
- Inside Windows, run scripts as SYSTEM via the Incus agent. If something must run in the
  user's session, use a scheduled task and put the files in `C:\Users\Public`
  (users can't read `C:\Windows\Temp`, see EXP-0026).
- Host freezes leave no logs. Before a risky test, tell the operator it may need a power cycle.

## 5. Planning mode

When told to plan only (or not to act): run nothing that changes state, and return, per step,
run / skip / partly run with reasons, the experiences you would apply or treat as leads, the
commands you would run with variables filled in, and the questions for the operator.

## 6. Verify and report

Run the step's **Verify** section and show the results. Report failures with the output.
Don't call a step done until it is verified. Say clearly what you did not test.

## 7. Record what you learn

If something failed, behaved differently from the guide, or needed a workaround, write an
experience from [templates/experience.md](templates/experience.md):

- new IDs: next free number; `confidence: observed-once`;
- if it confirms an existing experience, add a line under its **Confirmations** instead;
- anonymise (CONTRIBUTING.md checklist): no usernames, hostnames, IPs, serials, SIDs,
  computer names, emails, keys or passwords;
- run `python3 tools/check.py`.

Ask the operator before writing into this repository.
