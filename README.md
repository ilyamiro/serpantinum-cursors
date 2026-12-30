# Cursors

Pick, recolour and import mouse cursors from the bar of [Serpantinum](https://github.com/ilyamiro/serpantinum).

- Eight designs that come with it: three made for this plugin, and cursors from Android, Haiku, SerenityOS, Kenney and Graphen, which Linux did not have as a theme or only had in part
- Five of them take the colors of your shell, and change along with it. Accent, dark, light and your own colors work too
- 25 recommended cursors in 73 variants, and the whole cursor store of [pling.com](https://www.pling.com/browse?cat=107)
- Your own files: Linux themes, Windows cursor packs, single `.cur` and `.ani` files, or a `.png` of up to 2048 pixels
- The shapes are shown before you choose, moving ones included
- A button that brings your old cursor back

![Cursors](preview.png)

## Install

```sh
serpantinum plugin install serpantinum.cursors
```

Add **Cursors** to the bar and click it, or open it from the launcher or the menu of the shell. It needs `python3`, and nothing else.

## Importing

The button next to the tabs opens a file: `.zip`, `.tar.*`, `.7z`, `.rar`, `.cur`, `.ani`, `.png`, or the `.inf` or `index.theme` inside a folder. Windows packs are converted, and the shapes they lack are filled in with the closest one. `.7z` and `.rar` need `7z` or `bsdtar`.

## Compositors

The cursor changes right away on all of them, without a restart.

| | How it is kept |
| --- | --- |
| Hyprland | Set again when the shell starts |
| Umbriel | Saved by Umbriel itself |
| niri, Sway, Mango | In a small file next to your config, with one line in your config that includes it |

If your config can't be changed, as with Home Manager, or if it is Mango's `config.toml`, the popup shows the line to add. Apps that are already open may keep the old cursor until you open them again, and an app follows `XCURSOR_THEME` if your config sets it.

## What it changes

- Themes go to `~/.local/share/icons`. It only deletes the ones it made
- `~/.icons/default/index.theme`, the cursor lines of the GTK 3 and 4 `settings.ini`, and the cursor in gsettings
- On niri, Sway and Mango, `serpantinum-cursor.kdl` or `serpantinum-cursor.conf` and the line that includes it

**Restore old cursor** puts all of that back. Press it before you remove the plugin, because the cursor stays otherwise.

## Commands

```sh
serpantinum plugin popup serpantinum.cursors cursors toggle
serpantinum plugin ipc serpantinum.cursors use Serpent
serpantinum plugin ipc serpantinum.cursors size 32
serpantinum plugin ipc serpantinum.cursors reset
serpantinum plugin ipc serpantinum.cursors status
```

`use` takes the name of a design, of an installed cursor or of a recommended one.

## Privacy

Nothing is loaded until you ask for it. The store tab talks to pling.com, which sees what you search for, and recommended cursors come from GitHub. Those are checked against a known checksum, those from the store are not. A download is only read for pictures, and nothing in it is ever run.

It asks for the permission to run programs, for `python3` and your compositor, and for internet access, for the store and the downloads.

## Credits

Serpent, Facet and Sticker are part of this plugin, under the MIT license. The other designs were converted for it, and their shapes, sizes and colors were changed to fit:

| | By | License |
| --- | --- | --- |
| [Android](https://android.googlesource.com/platform/frameworks/base/) | The Android Open Source Project | [Apache-2.0](licenses/Android.txt) |
| [Kenney](https://kenney.nl/assets/cursor-pack) | Kenney | CC0-1.0 |
| [Haiku](https://github.com/haiku/haiku) | Haiku, Inc. | [MIT](licenses/Haiku.txt) |
| [SerenityOS](https://github.com/SerenityOS/serenity) | The SerenityOS developers | [BSD-2-Clause](licenses/SerenityOS.txt) |
| [Graphen](https://github.com/AlainRichell/Graphen-Cursors) | Alain Richel | CC0-1.0 |

The recommended cursors are not part of the plugin, only small pictures of them are. They are downloaded from their authors:

| | By | License |
| --- | --- | --- |
| [Bibata](https://github.com/ful1e5/Bibata_Cursor) | Abdulkaiz Khatri | GPL-3.0 |
| [macOS](https://github.com/ful1e5/apple_cursor) | Abdulkaiz Khatri | GPL-3.0 |
| [Phinger](https://github.com/phisch/phinger-cursors) | Philipp Schaffrath | CC-BY-SA-4.0 |
| [Google Dot](https://github.com/ful1e5/Google_Cursor) | Abdulkaiz Khatri | GPL-3.0 |
| [Posy](https://github.com/simtrami/posy-improved-cursor-linux) | Michiel de Boer | CC-BY-NC-4.0 |
| [Catppuccin](https://github.com/catppuccin/cursors) | Catppuccin | GPL-2.0 |
| [Rosé Pine](https://github.com/rose-pine/cursor) | Rosé Pine | GPL-3.0 |
| [Dracula](https://github.com/dracula/gtk) | Dracula Theme | GPL-3.0 |
| [Nordzy](https://github.com/guillaumeboehm/Nordzy-cursors) | Guillaume Boehm | GPL-3.0 |
| [Capitaine](https://github.com/sainnhe/capitaine-cursors) | Sainnhe Park | LGPL-3.0 |
| [BreezeX](https://github.com/ful1e5/BreezeX_Cursor) | Abdulkaiz Khatri | GPL-3.0 |
| [Fuchsia](https://github.com/ful1e5/fuchsia-cursor) | Abdulkaiz Khatri | GPL-3.0 |
| [Notwaita](https://github.com/ful1e5/notwaita-cursor) | Abdulkaiz Khatri | GPL-3.0 |
| [XCursor Pro](https://github.com/ful1e5/XCursor-pro) | Abdulkaiz Khatri | GPL-3.0 |
| [WhiteSur](https://github.com/vinceliuice/WhiteSur-cursors) | Vince Liuice | GPL-3.0 |
| [Vimix](https://github.com/vinceliuice/Vimix-cursors) | Vince Liuice | GPL-3.0 |
| [Layan](https://github.com/vinceliuice/Layan-cursors) | Vince Liuice | GPL-3.0 |
| [Graphite](https://github.com/vinceliuice/Graphite-cursors) | Vince Liuice | GPL-3.0 |
| [Arc](https://github.com/yeyushengfan258) | Yeyushengfan258 | GPL-3.0 |
| [Future](https://github.com/yeyushengfan258/Future-cursors) | Yeyushengfan258 | GPL-3.0 |
| [Lyra](https://github.com/yeyushengfan258/Lyra-Cursors) | Yeyushengfan258 | GPL-3.0 |
| [Mocu](https://github.com/sevmeyer/mocu-xcursor) | Severin Meyer | CC0-1.0 |
| [Frost Ribbon](https://github.com/amor-purus/FrostRibbon) | amor-purus | CC-BY-4.0 |
| [Cthulhu](https://github.com/CYoJkoY/CthulhuCursor) | CYoJkoY | CC-BY-4.0 |
| [Banana](https://github.com/ful1e5/banana-cursor) | Abdulkaiz Khatri | GPL-3.0 |

`art/` holds the drawings and the scripts that build the designs and the list.
