# Caravan

A trader's wagon for [Mosslight](https://github.com/DanSaren/mosslight), the storybook desktop for Arch Linux: good programs
and terminal tools, to install, open and remove with one click.

![The Caravan at dusk](docs/programs.jpg)

It comes with Mosslight: open *Caravan* in the start menu. On an older one, `mosslight-update` brings it.

- **Chosen, not crawled.** Every ware has a line on why it is on the wagon and one on what to know first, such as "closed
  source" or "needs a phone". The order is by how many Arch users have it.
- **Safe.** Only packages from the repositories your computer already trusts, built and signed by Arch. No AUR, no scripts
  from the web, no account.
- **Terminal tools, like add-ons for a game.** You see what a tool looks like before you take it. `zoxide`, `fzf`, `direnv`
  and others need a line in your shell to come alive: they get it, and a switch takes it out again.
- **Everything else, too.** The search goes on into the whole of Arch when the shelves do not have it.

![What terminal tools look like](docs/tools.jpg)

## How it is made

| | |
|---|---|
| `catalogue/programs`, `catalogue/tools` | what is for sale: one file per shelf |
| `catalogue/icons`, `samples`, `regard.json` | made by `tools/`: icons, pictures of tools, what users think |
| `qml/` | the window. `Stock.qml` is the only file that knows anything; the others draw |
| `lib/caravan/`, `bin/caravan` | the engine, which also works without the window: `bin/caravan` lists what it can do |
| `root/hand` | the one part that runs as root: 20 lines that can install, remove and update packages, and nothing else |
| `art/` | the wagon, painted by Mosslight's own painter from `caravan.c` |

The window never installs anything itself. It leaves a job with the engine, which works through them one by one and writes
down how far it is; so the window can be closed at any time. The engine asks polkit to start `root/hand`, and that is when
your password is asked for. It counts for a few minutes, and only for this one program.

**Nothing about you leaves the computer.** The numbers and icons are gathered once a month by GitHub, not by your copy.

### Putting something on a shelf

Add a line to a file in `catalogue/`, or a new file for a new shelf (`90-garden.json`), then:

    { "pkg": "krita", "name": "Krita", "hint": "Digital painting and animation",
      "why": "Made by painters, and it shows in the brushes.", "mind": "For painting more than for photos." }

    tools/gather.py          # its icon, and what people think of it
    tests/check.sh           # says what is missing

A tool also has `word` (what you type; `program` if that is called something else), `try` (what *Try it* runs) and, if it wants to live in the shell, a `hook`:
`{ "about": "The word z", "sh": "eval \"$(zoxide init bash)\"", "auto": true }`. With `auto` it is on once it is installed.
Its picture is a line in `tools/samples.py`, which runs the tool for real in a box with an invented home folder.

What belongs here: well kept, does its job without fuss, treats people decently, and is in Arch's repositories. Say honestly
what is wrong with it; there is always something.

### Working on it

    git clone https://github.com/DanSaren/mosslight-caravan
    ln -s "$PWD/mosslight-caravan" ~/mosslight/addons/caravan     # Mosslight leaves a linked add-on alone
    ./mosslight-caravan/install.sh                                # the part that belongs to root

The desktop reloads when a file in `qml/` is saved. `tools/release.sh 1.1.0` publishes a version.

## Thanks and rights

The Caravan is under the GPL, version 2, like Mosslight. Names and icons of programs belong to their makers; they come from
Arch's [list of programs](https://archlinux.org/packages/extra/any/archlinux-appstream-data/). User numbers are from
[pkgstats](https://pkgstats.archlinux.de), reviews from [ODRS](https://odrs.gnome.org), which GNOME Software and KDE Discover share.
