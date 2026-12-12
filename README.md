# Stanky's WoW: Forever Pre-BiS / BiS Tracker

A gear tracker for WoW: Forever, laid out like the in-game character sheet. Add your characters, import gear from the WoWSims exporter (`/wse`), and see pre-raid and raid best-in-slot upgrades for every class and spec.

**Open it:** https://stanky15.github.io/WoWForever-Gear-Tracker/

- Your characters and gear are saved in your own browser on that device. Use **Backup** to save them to a file, and **Restore** to load them on another device or browser.
- Items the tracker doesn't know yet are looked up on Wowhead automatically when you import them.
- A GitHub Action (`.github/workflows/update-items.yml`) checks Wowhead every night for new WoW Forever items and adds them to `items.json`. It can also be run by hand from the Actions tab with extra item IDs.

Item data and icons come from Wowhead. Stat weights are estimates.
