# Hangi Mono

Hangi Mono is a monospaced font for code and terminals. It is built from [Iosevka](https://github.com/be5invis/Iosevka) for the karazuri color themes, and Hangi Sans is its companion sans-serif.

Hangi (版木) is the carved wooden block that a woodblock print is made from.

## Design

- Dots on `i`, `j` and punctuation are squares, like the hanko seals on the karazuri site.
- The italic is cursive, and its free stroke ends, like the ends of `c`, `s` and the hooks of `f`, `j` and `t`, taper to a brush point. The karazuri themes use the italic for comments. The upright styles keep plain ends, which read better at code sizes.
- The `0` has a round dot, the moon from the karazuri mark.
- Look-alike characters are distinct: `0 O`, `1 l I |`, `` ` ' ``.
- Each character is 0.6 em wide, the same as JetBrains Mono.
- Programming ligatures are on: `->`, `=>`, `>=`, `!=`, `===` and more. Turn them off with your editor's ligature setting.
- Four styles: Regular, Italic, Bold and Bold Italic, plus a Nerd Font build with icons for prompts and terminal tools.

## Install

Download a zip from the [releases page](https://github.com/karazuri/hangi-mono/releases), or build it yourself (see below).

- **macOS.** Open each `.ttf` and click Install, or copy them to `~/Library/Fonts`.
- **Linux.** Copy the `.ttf` files to `~/.local/share/fonts`, then run `fc-cache -f`.

Use the Nerd Font files if your prompt or tools show icons, such as Starship, lazygit, Yazi or eza. Nerd Fonts removes spaces from family names, so that family is `HangiMono Nerd Font`.

| App | Setting |
|---|---|
| Ghostty | `font-family = "Hangi Mono"` |
| kitty | `font_family Hangi Mono` |
| WezTerm | `font = wezterm.font("Hangi Mono")` |
| VS Code | `"editor.fontFamily": "Hangi Mono"` and `"editor.fontLigatures": true` |
| Neovide | `vim.o.guifont = "Hangi Mono:h14"` |

## Build

```sh
brew install ttfautohint fontforge   # macOS; use your package manager elsewhere
./build.sh
SKIP_NERD=1 ./build.sh               # skip the Nerd Font, no fontforge needed
```

The build needs git, Node.js 20 or newer, Python 3, ttfautohint and, for the Nerd Font, fontforge. The first run clones Iosevka and the Nerd Fonts patcher into `.cache/` and takes several minutes. Output goes to `dist/`:

| Path | Contents |
|---|---|
| `dist/ttf/` | Hinted TTF, for desktop use |
| `dist/ttf-unhinted/` | Unhinted TTF |
| `dist/woff2/` | WOFF2 for the web |
| `dist/nerd-font/` | Nerd Font TTF |
| `dist/*.zip` | Release zips, each with `OFL.txt` |
| `dist/specimen.html` | Specimen page with the fonts embedded, including before-and-after rows for the brush italic |

`build.sh` runs these steps:

1. Iosevka, pinned to v34.9.2, builds unhinted TTFs from `build-plans.toml`.
2. `scripts/brush.py` tapers the free stroke ends of letters and digits in the italic styles. It keeps every point, so Iosevka's hinting control files still match.
3. ttfautohint hints each font with Iosevka's control files.
4. `scripts/fix_flags.py` clears an overlap flag that Iosevka writes on the wrong point. Browsers reject a font that has it.
5. fontTools compresses the WOFF2 files.
6. The Nerd Fonts patcher, pinned to v3.4.0, adds the icons.
7. `scripts/specimen.py` writes the specimen, and the build packs the zips.

To change a letter, set its variant in `build-plans.toml`. Iosevka lists every variant in [character-variants.md](https://github.com/be5invis/Iosevka/blob/main/doc/character-variants.md). The brush settings are constants at the top of `scripts/brush.py`. After any change, open `dist/specimen.html` and compare the before-and-after rows.

## Release

Releases are built on GitHub, not on a laptop.

1. Open **Actions**, pick **Release**, and click **Run workflow** on `main`.
2. Enter the version, like `0.2.0`. The release tag becomes `v0.2.0`.
3. When the build finishes, the run waits for approval. A reviewer of the `release` environment opens the run, clicks **Review deployments**, and approves it. The release is then published.

Tick **Dry run** to build without publishing. A dry run needs no approval. In every run the zips appear as an artifact on the workflow run for 14 days.

The first job stops unless the person who started the run has admin access to this repository. Owners of the karazuri organization have admin access to every repository. The job also stops if the version is not in `1.2.3` form or its tag already exists.

The publish step runs in the `release` environment, set up in **Settings > Environments**. Its rules require a reviewer's approval and allow it only from `main`. GitHub enforces those rules itself, so a changed copy of the workflow on another branch cannot publish.

The build runs `./build.sh` with `HANGI_VERSION` set to the version, so the fonts carry that version without a commit. The release gets the zips, the specimen page and notes generated from the commits since the last release. The version in `build-plans.toml` only applies to local builds.

## License

SIL Open Font License 1.1. See [OFL.txt](OFL.txt). Hangi Mono is a modified version of Iosevka by Renzhi Li, which uses the same license. The Nerd Font build adds icons from the [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts) project; their licenses are listed there.
