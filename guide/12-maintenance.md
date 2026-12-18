# 12 Maintenance

## Goal
Keep the setup recoverable: snapshots that restore what you expect, a healthy thin pool, and a
safe routine for updates.

## Applies when / skip when
- Always, after the setup.

## Steps
1. **Snapshots**
   - Take one before risky work: `incus snapshot create <vm> <name>`; name it after what follows
     (`pre-<change>-<date>`).
   - **Restore** also brings back the instance config of that time. Always:
     ```sh
     incus config show <vm> > before-restore.yaml
     incus snapshot restore <vm> <name>
     diff <(grep -v volatile before-restore.yaml) <(incus config show <vm> | grep -v volatile)
     ```
     and remove whatever came back that now lives in profiles ([EXP-0023](../experiences/EXP-0023-snapshot-restore-reverts-instance-config.md)).
   - After a restore, check Windows data disks (online, letters) and redo guest-side changes made since.
   - Delete old snapshots; thin snapshots grow as the disk changes.
2. **Pool health**:
   - LVM thin: watch data and metadata use; grow the pool before 80–90 %
     (`lvextend -L +<n>G <vg>/<thinpool>`). Over-provisioning is fine only if you watch it.
   - ZFS: `zpool status` (errors, scrub), `zpool list` (capacity); scrub monthly.
   - ZFS snapshots: `incus snapshot restore` only works for the latest snapshot unless the pool has
     `zfs.remove_snapshots=true` (then newer snapshots are deleted by the restore).
3. **After a hard reset**: if Incus won't start, check the pool (LVM: [EXP-0030](../experiences/EXP-0030-lvm-thin-pool-check-failed-after-unclean-stop.md); ZFS: `zpool status -x`).
4. **Starting and stopping the GPU VM**: shut down from inside Windows or `incus stop`; restart
   from inside Windows. Avoid `incus restart` ([EXP-0009](../experiences/EXP-0009-incus-restart-vfio-busy.md)).
5. **Updates**
   - Host kernel/firmware: after updating, reboot and re-run the verify sections of steps 01, 04, 05.
   - Incus: re-check `raw.qemu.conf` overrides (device names) and the watcher after upgrades.
   - Windows: the GPU driver block stays; update the GPU driver by hand.
   - DKMS modules rebuild automatically; check `dkms status` after kernel updates.
6. **Manual volume work**: unmount and deactivate before changing instance config
   ([EXP-0039](../experiences/EXP-0039-changing-config-while-volume-mounted-by-hand.md)).

## Verify
```sh
incus snapshot list <vm>
sudo lvs -o lv_name,data_percent,metadata_percent <vg>    # LVM
zpool status -x; zpool list                                # ZFS
systemctl is-active incus incus-devwatch
```

## Rollback
n/a (this step changes nothing by itself; each task names its own way back).

## Known experiences
- [EXP-0009](../experiences/EXP-0009-incus-restart-vfio-busy.md): check if `incus restart` fails on the GPU VM
- [EXP-0023](../experiences/EXP-0023-snapshot-restore-reverts-instance-config.md): check before every snapshot restore
- [EXP-0030](../experiences/EXP-0030-lvm-thin-pool-check-failed-after-unclean-stop.md): check if Incus won't start after a hard reset
- [EXP-0039](../experiences/EXP-0039-changing-config-while-volume-mounted-by-hand.md): check before editing config with a volume mounted by hand
- [EXP-0052](../experiences/EXP-0052-incus-create-commands-read-stdin-hang-in-agent-shells.md): check if `incus snapshot create` hangs without any operation on the server
