#!/usr/bin/env python3
"""Generate Armor HUD's mod menu icon: the corner of the HUD the mod draws.

A 64x64 corner of the screen at GUI scale 2, bottom left of the hotbar, on a plain dark ground.
Beside the hotbar, the stack ArmorElement draws: a diamond helmet, a red-dyed leather
chestplate, gold leggings and iron boots, head to foot, each the game's own item texture over
its durability bar in the inventory's green to red (the boots nearly broken, the empty part of
their bar showing pale as it does while it flashes), and beside the boots the shield's outline
an empty offhand gets. To the right, the hotbar's first slot with a sword in it, the hearts,
and over them in vanilla's armor row the mod's protection bar, notched every heart, under the
armor and toughness numbers.

Laid out the way ArmorElement places things (three pixels from the hotbar, the bar over the
hearts, the numbers two pixels above it), with two liberties so it fits 128px at a whole-number
scale: items are drawn at their full sixteen pixels rather than three quarters, and the stack
is packed by each piece's drawn rows so all four fit the height. Everything is at x2.

Pure stdlib PNG reader and writer (zlib + struct) so it runs without Pillow, the same script
generated art approach as the rest of the suite. Deterministic: re-running produces identical
bytes. Source pixels are read out of the vanilla Minecraft jar and the mod's toughness sprite
and scaled nearest neighbour, never smoothed.

Usage: python3 generate_icon.py [path/to/minecraft.jar]
"""


import colorsys
import glob
import os
import struct
import sys
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))

CLEAR = (0, 0, 0, 0)
_JAR = None


def minecraft_version():
    """The version this mod targets, so the icon is cut from the same jar the
    mod is built against rather than whatever happens to be cached."""
    path = os.path.join(HERE, "gradle.properties")
    if not os.path.exists(path):
        return None
    for line in open(path):
        key, sep, value = line.partition("=")
        if sep and key.strip() == "minecraft_version":
            return value.strip()
    return None


def find_jar():
    """Loom caches the remapped Minecraft jars after a build; that is where the
    vanilla art comes from. Override with an argument or $MINECRAFT_JAR."""
    global _JAR
    if _JAR:
        return _JAR
    if len(sys.argv) > 1:
        _JAR = sys.argv[1]
        return _JAR
    if os.environ.get("MINECRAFT_JAR"):
        _JAR = os.environ["MINECRAFT_JAR"]
        return _JAR
    cache = os.path.expanduser("~/.gradle/caches/fabric-loom")
    names = ("minecraft-merged.jar", "minecraft-client.jar")
    found = []
    version = minecraft_version()
    if version:
        for name in names:
            found += glob.glob(os.path.join(cache, version, name))
    if not found:
        for name in names:
            found += glob.glob(os.path.join(cache, "*", name))
    if not found:
        sys.exit("no cached Minecraft jar found: build the mod once, "
                 "or pass a jar path as the first argument")
    _JAR = max(found, key=os.path.getmtime)
    return _JAR


def vanilla(name):
    """Read assets/minecraft/textures/<name> out of the vanilla jar."""
    with zipfile.ZipFile(find_jar()) as jar:
        return decode_png(jar.read("assets/minecraft/textures/" + name))


def decode_png(data):
    """Minimal PNG reader: no interlacing, every colour type and bit depth
    vanilla actually ships. Returns rows of RGBA tuples."""
    pos = 8
    idat = b""
    width = height = depth = ctype = None
    palette = trns = None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
            assert interlace == 0, "interlaced PNG not supported"
        elif tag == b"PLTE":
            palette = body
        elif tag == b"tRNS":
            trns = body
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break

    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    stride = (width * channels * depth + 7) // 8
    step = max(1, (channels * depth) // 8)
    raw = zlib.decompress(idat)
    out = bytearray(stride * height)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if filt == 1:
            for i in range(step, stride):
                line[i] = (line[i] + line[i - step]) & 0xFF
        elif filt == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                a = line[i - step] if i >= step else 0
                b = prev[i]
                c = prev[i - step] if i >= step else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line

    pixels = []
    if depth < 8:
        per = 8 // depth
        mask = (1 << depth) - 1
        for y in range(height):
            base = y * stride
            row = []
            for x in range(width):
                i = x * channels
                value = (out[base + i // per] >> (8 - depth * (i % per + 1))) & mask
                if ctype == 3:
                    r, g, b = palette[value * 3:value * 3 + 3]
                    a = trns[value] if trns and value < len(trns) else 255
                    row.append((r, g, b, a))
                else:
                    v = value * 255 // mask
                    key = trns and (trns[0] << 8 | trns[1]) == value
                    row.append((v, v, v, 0 if key else 255))
            pixels.append(row)
        return pixels

    for y in range(height):
        base = y * stride
        row = []
        for x in range(width):
            i = base + x * channels
            if ctype == 6:
                row.append(tuple(out[i:i + 4]))
            elif ctype == 2:
                rgb = bytes(out[i:i + 3])
                key = trns and bytes(trns[1::2]) == rgb
                row.append((out[i], out[i + 1], out[i + 2], 0 if key else 255))
            elif ctype == 4:
                row.append((out[i], out[i], out[i], out[i + 1]))
            elif ctype == 0:
                # A grey image's tRNS names one grey level that is clear: iron_ingot.png uses it.
                key = trns and trns[1] == out[i]
                row.append((out[i], out[i], out[i], 0 if key else 255))
            else:
                r, g, b = palette[out[i] * 3:out[i] * 3 + 3]
                a = trns[out[i]] if trns and out[i] < len(trns) else 255
                row.append((r, g, b, a))
        pixels.append(row)
    return pixels


def write_png(path, pixels):
    """pixels: rows of RGBA tuples."""
    height = len(pixels)
    width = len(pixels[0])
    raw = b"".join(b"\x00" + b"".join(bytes(px) for px in row) for row in pixels)

    def chunk(tag, body):
        c = tag + body
        return struct.pack(">I", len(body)) + c + struct.pack(">I", zlib.crc32(c))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%dx%d)" % (path, width, height))


def scale(pixels, n):
    """Nearest neighbour only: these are pixel textures, never smooth them."""
    return [[px for px in row for _ in range(n)] for row in pixels for _ in range(n)]

def here(path):
    """A texture this mod ships, read from the repo rather than the jar."""
    with open(os.path.join(HERE, path), "rb") as f:
        return decode_png(f.read())



def blend(dst, src):
    """src over dst, the way the GUI composites a translucent sprite."""
    a = src[3]
    if a == 255:
        return src
    if a == 0:
        return dst
    return tuple((src[i] * a + dst[i] * (255 - a)) // 255 for i in range(3)) + (255,)


def paste(canvas, sprite, left, top, colour=None):
    """Lay sprite over canvas with its alpha, optionally multiplied by an ARGB tint the way
    blitSprite tints, skipping anything off the edge."""
    for y, row in enumerate(sprite):
        for x, px in enumerate(row):
            if px[3] == 0 or not (0 <= top + y < len(canvas) and 0 <= left + x < len(canvas[0])):
                continue
            if colour:
                px = (px[0] * colour[0] // 255, px[1] * colour[1] // 255, px[2] * colour[2] // 255,
                      px[3] * colour[3] // 255)
            canvas[top + y][left + x] = blend(canvas[top + y][left + x], px)


def rect(canvas, left, top, width, height, colour):
    for y in range(top, top + height):
        for x in range(left, left + width):
            if 0 <= y < len(canvas) and 0 <= x < len(canvas[0]):
                canvas[y][x] = blend(canvas[y][x], colour)


def fill(colour, width, height):
    return [[colour] * width for _ in range(height)]


def crop(pixels, left, top, width, height):
    return [row[left:left + width] for row in pixels[top:top + height]]


def tint(pixels, colour):
    return [[(px[0] * colour[0] // 255, px[1] * colour[1] // 255, px[2] * colour[2] // 255, px[3])
             for px in row] for row in pixels]


def rows_used(sprite):
    """The first and last rows with anything drawn in them."""
    used = [y for y, row in enumerate(sprite) if any(px[3] for px in row)]
    return used[0], used[-1]


def bar_colour(remaining):
    """ItemStack.getBarColor: hue from green at whole down to red at broken."""
    r, g, b = colorsys.hsv_to_rgb(max(0.0, remaining) / 3.0, 1.0, 1.0)
    return (round(r * 255), round(g * 255), round(b * 255), 255)


def text(canvas, string, left, top, colour):
    """Vanilla's bitmap font with its drop shadow (a quarter of the colour, one pixel down
    and right), as the HUD draws numbers. Each glyph is as wide as its widest column plus one."""
    font = vanilla("font/ascii.png")
    shadow = (colour[0] // 4, colour[1] // 4, colour[2] // 4, 255)
    x = left
    for ch in string:
        code = ord(ch)
        glyph = crop(font, code % 16 * 8, code // 16 * 8, 8, 8)
        width = max((gx for row in glyph for gx, px in enumerate(row) if px[3]), default=2) + 1
        for dx, dy, c in ((1, 1, shadow), (0, 0, colour)):
            for gy, row in enumerate(glyph):
                for gx, px in enumerate(row):
                    if px[3] and 0 <= top + gy + dy < len(canvas) and 0 <= x + gx + dx < len(canvas[0]):
                        canvas[top + gy + dy][x + gx + dx] = c
        x += width + 1
    return x


OUT = os.path.join(HERE, "src/client/resources/assets/armor-hud-justfatlard/icon.png")
TOUGHNESS = "src/client/resources/assets/armor-hud-justfatlard/textures/gui/sprites/hud/toughness.png"

GUI = 64          # the icon is a 64x64 corner of the HUD at GUI scale 2
TRACK = (0, 0, 0, 0xC0)
WARNING = (255, 255, 255, 0xB0)
SHIELD = (0xC6, 0xC7, 0xD2, 255)
SHIELD_LIGHT_HITS = (0xC6, 0xC7, 0xD2, 0x70)
HEART_NOTCH = (0, 0, 0, 0x70)
EMPTY_SLOT_TINT = (255, 255, 255, 0x80)
RED_DYE = (0xB0, 0x2E, 0x26, 255)
GROUND = (0x1E, 0x22, 0x2A, 255)


def leather(piece):
    """A dyed leather item: the grey base multiplied by the dye, its untinted overlay on top."""
    out = tint(vanilla("item/leather_%s.png" % piece), RED_DYE)
    paste(out, vanilla("item/leather_%s_overlay.png" % piece), 0, 0)
    return out


def build_icon():
    # A plain dark ground behind the HUD, so the pieces and their bars are what you see.
    hud = fill(GROUND, GUI, GUI)
    # The hotbar's left end, far enough in that the stack beside it clears the edge.
    hotbar_x = 38

    # The hotbar's left end along the bottom, its first slot selected with a sword in it.
    hotbar = vanilla("gui/sprites/hud/hotbar.png")
    paste(hud, hotbar, hotbar_x, GUI - 22)
    paste(hud, vanilla("gui/sprites/hud/hotbar_selection.png"), hotbar_x - 1, GUI - 23)
    paste(hud, vanilla("item/diamond_sword.png"), hotbar_x + 3, GUI - 19)

    # Hearts above it: full health.
    heart_top = GUI - 39
    for i in range(10):
        paste(hud, vanilla("gui/sprites/hud/heart/container.png"), hotbar_x + i * 8, heart_top)
        paste(hud, vanilla("gui/sprites/hud/heart/full.png"), hotbar_x + i * 8, heart_top)

    # Over the hearts, in vanilla's armor row: the bar of what a full-health hit leaves you.
    # 14 armor and 5 toughness stop 56% of a light hit and 31% of a heavy one: solid to 31%,
    # paler on to 56%, notched every heart.
    row = heart_top - 10
    bar_top = row + 9 - 3
    rect(hud, hotbar_x, bar_top, 81, 3, TRACK)
    rect(hud, hotbar_x, bar_top, round(0.56 * 81), 3, SHIELD_LIGHT_HITS)
    rect(hud, hotbar_x, bar_top, round(0.31 * 81), 3, SHIELD)
    for heart in range(1, 10):
        rect(hud, hotbar_x + heart * 8, bar_top, 1, 3, HEART_NOTCH)
    # Armor points and toughness over it.
    num_top = bar_top - 2 - 9
    paste(hud, vanilla("gui/sprites/hud/armor_full.png"), hotbar_x, num_top)
    cursor = text(hud, "14", hotbar_x + 10, num_top + 1, (255, 255, 255, 255))
    paste(hud, here(TOUGHNESS), cursor + 1, num_top)
    text(hud, "5", cursor + 11, num_top + 1, (255, 255, 255, 255))

    # The stack beside the hotbar, head to foot, each piece over its durability bar.
    pieces = [
        (vanilla("item/diamond_helmet.png"), 1.0),
        (leather("chestplate"), 0.85),
        (vanilla("item/golden_leggings.png"), 0.45),
        (vanilla("item/iron_boots.png"), 0.06),
    ]
    right = hotbar_x - 3
    shield_x = right - 16
    x = shield_x - 17
    heights = []
    for sprite, _ in pieces:
        first, last = rows_used(sprite)
        heights.append((first, last))
    total = sum(last - first + 1 + 2 for first, last in heights) + len(pieces) - 1
    y = GUI - 3 - total
    for (sprite, remaining), (first, last) in zip(pieces, heights):
        paste(hud, sprite, x, y - first)
        bar_y = y + last - first + 1
        low = remaining < 0.10
        rect(hud, x, bar_y, 16, 2, WARNING if low else TRACK)
        rect(hud, x, bar_y, max(1, round(remaining * 16)), 2, bar_colour(remaining))
        boots_bar = bar_y
        y = bar_y + 3
    # Beside the boots: an empty offhand, so the shield's outline.
    paste(hud, vanilla("gui/sprites/container/slot/shield.png"), shield_x, boots_bar - 15, EMPTY_SLOT_TINT)

    return scale(hud, 2)


if __name__ == "__main__":
    icon = build_icon()
    assert len(icon) == 128 and len(icon[0]) == 128, "mod menu icons are 128x128"
    write_png(OUT, icon)
