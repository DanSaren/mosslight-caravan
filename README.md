# Caravan

A trader's wagon for Arch Linux: good programs and terminal tools, to install, open and remove without fuss. It comes with
[Mosslight](https://github.com/DanSaren/mosslight), the storybook desktop, and runs just as well without it.

![The Caravan in a terminal](docs/terminal.png)

| You have | You get |
|---|---|
| no desktop, or like it in the terminal | **the shop in letters**, with the terminal tools. Type `caravan` |
| GNOME, KDE, Sway, anything else | that, and **the shop in a window**, with programs as well |
| Mosslight | both already: open *Caravan* in the start menu, or type `caravan`. On an older one, `mosslight-update` brings it |

Without Mosslight, one line fetches it. It asks whether you want the window, too:

    curl -fsSL https://raw.githubusercontent.com/DanSaren/mosslight-caravan/main/get.sh | bash

`caravan upgrade` brings a newer version, and `~/.local/share/caravan/install.sh --remove` takes it out again. The terminal
version needs only Python and sudo. The window also needs quickshell and two fonts, all from Arch.

![The Caravan in a window](docs/programs.jpg)

- **Chosen, not crawled.** Every ware has a line on why it is on the wagon and one on what to know first, such as "closed
  source" or "needs a phone". The order is by how many Arch users have it.
- **Safe.** Only packages from the repositories your computer already trusts, built and signed by Arch. No AUR, no scripts
  from the web, no account.
- **Terminal tools, like add-ons for a game.** You see what a tool looks like before you take it. `zoxide`, `fzf`, `direnv`
  and others need a line in your shell to come alive: they get it (bash, zsh or fish), and a switch takes it out again.
- **Everything else, too.** The search goes on into the whole of Arch when the shelves do not have it.

![What terminal tools look like](docs/tools.jpg)

### In the terminal

| | |
|---|---|
| arrows, `h j k l`, mouse | choose a ware; left and right change the shelf |
| Enter | install it, or try it, remove it, let it into your shell |
| `/` | search all of Arch |
| Tab | the shop, or your pack |
| `u`, `c`, `?`, `q` | update everything, call off, help, leave |

You can leave while something is being installed; it finishes by itself. `NO_COLOR=1` and `CARAVAN_STILL=1` (nothing moves)
are respected.

## How it is made

| | |
|---|---|
| `catalogue/programs`, `catalogue/tools` | what is for sale: one file per shelf |
| `catalogue/icons`, `samples`, `regard.json` | made by `tools/`: icons, pictures of tools, what users think |
| `lib/caravan/`, `bin/caravan` | the engine. It knows no window: `caravan --help` lists what it can do |
| `lib/caravan/host.py`, `keys.py` | the only two places that know what computer this is: with Mosslight or without, which shell, who asks for the password |
| `lib/caravan/tui/` | the shop in letters: `app.py` decides, `views.py` and `scene.py` draw, `screen.py` speaks with the terminal |
| `qml/` | the shop in a window. `Stock.qml` is the only file that knows anything; the others draw |
| `desk/` | what the window needs where there is no Mosslight: stand-ins in `core/`, and Mosslight's own parts, copied by `tools/borrow.sh` |
| `root/hand` | the one part that runs as root: 20 lines that can install, remove and update packages, and nothing else |
| `art/` | the wagon, painted by Mosslight's own painter from `caravan.c` |

Neither shop installs anything itself. It leaves a job with the engine, which works through them one by one and writes down
how far it is; so the shop can be closed at any time. The engine has `root/hand` started, by polkit for a window and by sudo
for a terminal, and that is when your password is asked for. In the terminal the Caravan draws the question and passes the
answer straight on to sudo; it is not written down anywhere.

**Nothing about you leaves the computer.** The numbers and icons are gathered once a month by GitHub, not by your copy.

### Putting something on a shelf

Add a line to a file in `catalogue/`, or a new file for a new shelf (`90-garden.json`), then:

    { "pkg": "krita", "name": "Krita", "hint": "Digital painting and animation",
      "why": "Made by painters, and it shows in the brushes.", "mind": "For painting more than for photos." }

    tools/gather.py          # its icon, and what people think of it
    tests/check.sh           # says what is missing

A tool also has `word` (what you type; `program` if that is called something else), `try` (what *Try it* runs) and, if it
wants to live in the shell, a `hook`: `{ "about": "The word z", "init": "zoxide init {shell}", "auto": true }`. A tool without
such a command has `sh` with the lines themselves, and `fish` for that shell. With `auto` it is on once it is installed.
Its picture is a line in `tools/samples.py`, which runs the tool for real in a box with an invented home folder.

What belongs here: well kept, does its job without fuss, treats people decently, and is in Arch's repositories. Say honestly
what is wrong with it; there is always something.

### Working on it

    git clone https://github.com/DanSaren/mosslight-caravan
    ln -s "$PWD/mosslight-caravan" ~/mosslight/addons/caravan     # Mosslight leaves a linked add-on alone
    ./mosslight-caravan/install.sh                                # the part that belongs to root, and the word caravan

Without Mosslight, `install.sh --window` does the same for a copy in any folder. `tests/check.sh` tries the engine and the
terminal version without installing anything. The desktop reloads when a file in `qml/` is saved. `tools/release.sh 1.1.0` publishes a version.

## Thanks and rights

The Caravan is under the GPL, version 2, like Mosslight. Names and icons of programs belong to their makers; they come from
Arch's [list of programs](https://archlinux.org/packages/extra/any/archlinux-appstream-data/). User numbers are from
[pkgstats](https://pkgstats.archlinux.de), reviews from [ODRS](https://odrs.gnome.org), which GNOME Software and KDE Discover share.
