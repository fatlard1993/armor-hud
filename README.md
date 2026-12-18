# Armor HUD

<a href="https://fatlard1993.github.io/ender-index/mod/github/fatlard1993/armor-hud"><img src="https://fatlard1993.github.io/ender-index/badge.svg" alt="Get it on ender index"></a>

Vanilla's armor bar is ten chestplates that tell you one number. This one tells you what you are wearing, and what it actually does when you get hit.

![A trimmed diamond helmet, a dyed leather chestplate, worn netherite leggings and iron boots nearly broken, stacked beside the hotbar over their durability bars with a shield beside the boots; above the hearts, 14 armor and 5 toughness, and a bar keeping three of ten hearts from a heavy hit](screenshots/armor-row.jpg)

## What it shows

- **Beside the hotbar**: the helmet, chestplate, leggings and boots you are wearing, stacked head to foot to the left of the hotbar, each over its durability bar. When a piece gets low, the empty part of its bar flashes. A shield in your offhand joins them.
- **Above the hearts**: your armor points, your toughness, and a bar laid over your hearts that shows what they are worth. Full iron reads `60-20%`, full netherite `80-64%`.

It all shows whenever vanilla's armor would: not in creative, not with the HUD hidden, and not while you wear nothing.

## Learn more

- [Beside the hotbar](docs/hotbar.md): the armor icons, their durability bars and how they flash, empty slots, the elytra, and the shield.
- [Above the hearts](docs/hearts.md): what the bar over your hearts measures, how to read its numbers, and what Protection adds.
- [Config](docs/config.md): `config/armor-hud.json` and what each setting does.

## Setting it up

### Config

Every setting is also in Pandorical's mod menu, under Armor HUD, when Pandorical is installed: a change there is written to the file, and a change to the file shows up there.

`config/armor-hud.json`, written out in full on first run and re-read about once a second, so you can leave the game running while you change it.

### Works with other mods

Detail Armor Bar Reconstructed and Armor Chroma redraw the armor bar too. Each is listed as a conflict in this mod's manifest, so the loader says so at startup.

### Installing

Client-side only. Nothing needs to be installed on the server. Needs Fabric API; Pandorical (15.0.0 or later) is optional, and puts the settings in its mod menu.

### Development

Building is in [DEVELOPMENT.md](DEVELOPMENT.md).

### License

MIT, see [LICENSE](LICENSE).
