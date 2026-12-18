# Config

Every setting is also in Pandorical's mod menu, under Armor HUD, when Pandorical is installed: a change there is written to the file, and a change to the file shows up there.

`config/armor-hud.json`, written out in full on first run and re-read about once a second, so you can leave the game running while you change it.

```json
{
  "enabled": true,
  "showProtection": true,
  "shieldWithArmor": true,
  "showEmptySlots": true,
  "lowDurabilityPercent": 10
}
```

`enabled: false` brings back vanilla's row. `showProtection` is the row above the hearts. `shieldWithArmor: false` leaves a shield in vanilla's offhand slot. `showEmptySlots: false` drops the outlines of empty slots. `lowDurabilityPercent` is how much durability a piece has left, in percent, when its bar starts to flash; 0 turns the flashing off.

Delete the file to get the defaults back.
