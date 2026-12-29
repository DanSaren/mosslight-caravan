#!/usr/bin/python3
"""Takes the small pictures of the terminal tools: runs each for real and keeps what the screen shows, letters and colours.

    tools/samples.py FOLDER [PACKAGE...]     FOLDER holds the unpacked packages (FOLDER/usr/bin/btop ...)

Every tool runs in a box of its own (bwrap) with an invented home folder and an invented name, and without a network, so
nothing about the computer it is made on gets into the pictures. Writes catalogue/samples/<package>.json:
{"rows": [[[text, colour, background, bold], ...], ...]}, where a colour is 0-15 (the desktop's own), "#rrggbb" or null.

Needs bubblewrap 0.11 and pyte (python-pyte), which may lie in FOLDER too."""
import glob
import json
import os
import pty
import re
import select
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
WIDE, HIGH = 50, 13  # letters

# run: the command; keys: typed after a while; size: of the terminal it believes in; at: the corner that is kept;
# wait: seconds. Programs that fill the screen need a size, the others get a tall one of which the beginning is kept
FULL = (WIDE, HIGH)
SAMPLES = {
    "fzf": dict(run="fd -t f . ~ | sed 's|/home/robin/||' | fzf --height=100% --layout=reverse --prompt='find > '", keys="ale", size=FULL),
    "ripgrep": dict(run="cd ~/tales && rg -i lantern -m 3 --sort path"),
    "fd": dict(run="cd ~ && LS_COLORS='di=36:*.md=33:*.py=32:*.png=35:*.txt=0' fd -t f"),
    "zoxide": dict(run="for d in ~/tales/north ~/maps ~/garden; do zoxide add $d; zoxide add $d; done; zoxide add ~/garden; cd /; "
                       "say 'z nor'; cd \"$(zoxide query nor)\"; pwd; say 'z gard'; cd \"$(zoxide query gard)\"; pwd; say 'zoxide query -ls'; zoxide query -ls"),
    "eza": dict(run="cd ~ && eza -l --no-user --no-permissions --icons=never --total-size --group-directories-first --time-style=+%d.%m; echo; cd garden; eza --tree --git -l --no-user --no-permissions --no-time"),
    "yazi": dict(run="cd ~/tales && yazi", keys="j", size=(76, HIGH), at=(9, 0), wait=3),
    "bat": dict(run="bat --color=always --theme=ansi --paging=never ~/garden/water.py"),
    "glow": dict(run="glow -s dark -w 48 ~/README.md", wait=6),
    "jq": dict(run="jq -C . ~/maps/road.json"),
    "micro": dict(run="micro ~/garden/water.py", wait=2, size=FULL),
    "neovim": dict(run="nvim -u NONE -c 'syntax on' -c 'set number noswapfile background=dark notermguicolors laststatus=2' ~/garden/water.py", wait=2, size=FULL),
    "helix": dict(run="helix -c /dev/null ~/garden/water.py", keys="jjw", wait=2, size=FULL),
    "sd": dict(run="cd ~; say 'cat note'; cat note; say 'sd copper silver note'; sd copper silver note; say 'cat note'; cat note"),
    "btop": dict(run="mkdir -p ~/.config/btop; printf 'custom_cpu_name=\"Lantern\"\\nshown_boxes=\"cpu\"\\ntheme_background=False\\nupdate_ms=250\\nshow_uptime=False\\nshow_battery=False\\n' > ~/.config/btop/btop.conf; "
                     "(while :; do sha1sum < /dev/zero > /dev/null & p=$!; sleep 1.1; kill $p; sleep .7; done) 2> /dev/null & btop --force-utf", size=(80, 24), at=(29, 8), wait=11),
    "fastfetch": dict(run="fastfetch --logo arch_small --structure Title:Separator:OS:Shell:Terminal:Locale", wait=2),
    "dust": dict(run="cd ~ && rm -rf garden/.git && dust -w 48 -n 9"),
    "ncdu": dict(run="rm -rf ~/garden/.git; ncdu --color off ~", wait=2, size=FULL),
    "hyperfine": dict(run="cd ~; hyperfine -N --warmup 2 -r 12 'ls /usr/bin' 'find /usr/share/doc -maxdepth 1'", wait=5, size=(96, 40)),
    "lazygit": dict(run="mkdir -p ~/.config/lazygit; echo 'disableStartupPopups: true' > ~/.config/lazygit/config.yml; cd ~/garden && lazygit", size=(110, 28), wait=4, keys="2"),
    "git-delta": dict(run="cd ~/garden && git -c core.pager=cat diff | delta --width 50 --line-numbers --syntax-theme ansi --paging never"),
    "tmux": dict(run="cd ~ && tmux -f /dev/null new 'cat README.md; sleep 9' \\; split-window -h 'ls -1; sleep 9' \\; split-window -v 'cat note; sleep 9'", wait=2, size=FULL),
    "zellij": dict(run="cd ~ && zellij --layout compact options --show-startup-tips false", keys="\rls\rcat note\r", wait=8, size=FULL),
    "just": dict(run="cd ~/garden; say 'just --list'; just --list --color always; say 'just water'; just --color always water"),
    "direnv": dict(run="cd ~/garden; direnv allow; say 'cd garden'; eval \"$(direnv export bash)\"; say 'echo $SEASON'; echo $SEASON; cd ~; say 'cd ..'; eval \"$(direnv export bash)\"; say 'echo $SEASON'; echo $SEASON"),
    "tokei": dict(run="cd ~/garden && tokei -c 80 | cut -c1-28,34-55"),
    "gping": dict(run="mkdir ~/bin; printf '#!/bin/bash\\nsleep 0.0$((RANDOM %% 3 + 1))\\n' > ~/bin/harbour; printf '#!/bin/bash\\nsleep 0.0$((RANDOM %% 4 + 4))\\n' > ~/bin/hill-gate; chmod +x ~/bin/*; "
                      "export PATH=~/bin:$PATH; gping -n 0.2 --buffer 7 --cmd harbour hill-gate", wait=9, size=FULL),
    "xh": dict(run="cd ~/maps && (python3 -m http.server 8080 >/dev/null 2>&1 &) ; sleep 1.5; say 'xh :8080/road.json'; xh -b --pretty=all --style=auto :8080/road.json", wait=4),
    "starship": dict(run="cd ~/garden; p() { printf \"$(starship prompt | sed 's/\\\\\\[//g;s/\\\\\\]//g')\"; echo \"$1\"; }; p 'git add water.py'; git add water.py; p 'cd ../tales'; cd ../tales; p"),
    "fish": dict(run="cd ~ && fish --no-config -i -C 'function fish_prompt; set_color green; echo -n \"~ > \"; set_color normal; end; function fish_greeting; end'", keys="ls tales\rcat no", wait=2, size=FULL),
    "ouch": dict(run="cd ~; say 'ouch compress tales maps trip.zip'; ouch -q compress tales maps trip.zip; say 'ouch list --tree trip.zip'; ouch list --tree trip.zip"),
    "restic": dict(run="cd ~; export RESTIC_PASSWORD=x; restic init -q -r /tmp/r; say 'restic backup tales maps'; restic backup -r /tmp/r tales maps 2>&1 | grep -v '^$'", wait=5, size=(96, 40)),
    "cmatrix": dict(run="cmatrix -b", wait=5, size=FULL),
    "asciiquarium": dict(run="asciiquarium", size=(74, 26), at=(24, 4), wait=9),
    "sl": dict(run="sl", size=(84, 16), at=(24, 0), wait=1.6),
    "cowsay": dict(run="cowsay 'Good wares today. Mind the wheel.'"),
    "lolcat": dict(run="cat ~/lantern.txt | lolcat -f -S 12 -F .12"),
}

# These need a network, an account or a graphics card, so they are drawn by hand after the real thing.
DRAWN = {
    "duf": """~G╭───────────────────────────────────────────────╮
│~/ 2 local devices                               ~G│
├────────────┬──────┬───────────────────────────┤
│~/ MOUNTED ON ~G│~/ SIZE ~G│~/            USE%           ~G│
├────────────┼──────┼───────────────────────────┤
│~/ ~b/          ~G│~/ 120G ~G│~/ [~g#######~/............]  36% ~G│
│~/ ~b/home      ~G│~/ 880G ~G│~/ [~y##############~/.....]  74% ~G│
╰────────────┴──────┴───────────────────────────╯""",
    "nvtop": """~B Device 0 ~/ [~cRadeon RX 7600~/]
~b GPU ~/ 2655MHz ~b MEM ~/ 2250MHz ~b TEMP~/ 58°C ~b POW~/ 96W
~g GPU[~/||||||||||||      62%~g] MEM[~/||||  3.1G/8G~g]
~G  100│~/                          ~G╭─╮      ~G
   75│~c      ╭──╮    ╭───╮      ╭─╯ ╰──╮
~G   50│~c  ╭───╯  ╰──╮ │   ╰─╮  ╭─╯      ╰───
~G   25│~c──╯         ╰─╯     ╰──╯
~G    0│~y────────────────────────────────────────
~/~V   PID USER   GPU   MEM  Command               ~/
  4121 robin  ~g 58%~/  2.4G  supertuxkart
  1040 robin  ~g  4%~/  310M  Hyprland""".replace("Hyprland", "labwc"),
    "github-cli": """~g~~ >~/ gh pr status

~BCurrent branch~/
  ~g#12~/  Water the thyme too ~c[thyme]~/
   ~g✓ Checks passing~/  ~g+ Approved~/

~BCreated by you~/
  ~g#11~/  A gate for the garden ~c[gate]~/
   ~y- Checks pending~/

~BRequesting a code review from you~/
  ~GYou have no pull requests to review~/""",
    "yt-dlp": """~g~~ >~/ yt-dlp https://example.org/kettle-song

[~yexample~/] kettle-song: Downloading webpage
[~yinfo~/] kettle-song: Downloading 1 format: 1080p
[download] Destination: Kettle Song.mp4
[download] ~c 64.2%~/ of  84.10MiB at ~g 9.41MiB/s~/
           ETA ~y00:03~/""",
    "aria2": """~g~~ >~/ aria2c -x4 https://example.org/atlas.iso

~c[#2089b0 1.1GiB/2.4GiB(46%) CN:4 DL:~g38MiB~c ETA:~y35s~c]~/
~G-------------------------------------------------~/
Download Results:
gid   |stat|avg speed  |path
~G======+====+===========+=========================~/
2089b0|~gOK~/  |  37MiB/s  |~~/atlas.iso""",
    "croc": """~g~~ >~/ croc send map.png
Sending 'map.png' (87.0 kB)
Code is: ~y4821-copper-lantern-north~/

On the other computer run
  ~ccroc 4821-copper-lantern-north~/

Sending (->192.0.2.14:51820)
map.png ~g100% |████████████████████|~/ (87 kB)""",
    "mtr": """~B            My traceroute~/
hollow -> archlinux.org
~B                       Loss%  Snt  Avg  Best  Wrst~/
 1. gateway             ~g0.0%~/   24  0.6   0.4   1.9
 2. 192.0.2.1           ~g0.0%~/   24  4.8   3.9   9.2
 3. 198.51.100.17       ~y4.2%~/   24 11.3   9.8  31.0
 4. 198.51.100.40       ~g0.0%~/   24 12.1  10.9  18.4
 5. 203.0.113.9        ~r12.5%~/   24 38.7  22.0  96.3
 6. archlinux.org       ~g0.0%~/   24 23.5  22.1  27.8""",
    "tealdeer": """~g~~ >~/ tldr tar

  Archiving utility.

  ~gCreate an archive from files:~/
      ~ctar cf ~ytarget.tar file1 file2~/

  ~gExtract an archive where you are:~/
      ~ctar xvf ~ysource.tar.gz~/

  ~gList what is in it:~/
      ~ctar tvf ~ysource.tar~/""",
    "pass": """~g~~ >~/ pass
Password Store
├── ~bgarden~/
│   └── gate
├── ~bletters~/
│   ├── harbour
│   └── hill-gate
└── kettle
~g~~ >~/ pass -c letters/harbour
Copied letters/harbour to clipboard.
Will clear in 45 seconds.""",
    "nethack": """~/The kitten eats a tripe ration.

      ~G------------~/          ~G-------~/
      ~G|~/..........~y+~G######    |~/.....~G|~/
      ~G|~/...~B@~/~yf~/.....~G|~/     ~G#    |~/..~r{~/..~G|~/
      ~G|~/......~c%~/...~G|~/     ~G####~y-~/..~y$~/..~G|~/
      ~G|~/....~m)~/.....~G|~/          ~G|~/..~g>~/..~G|~/
      ~G------------~/          ~G-------~/

Robin the Stripling     St:17 Dx:12 Co:16 Neutral
Dlvl:2 $:47 HP:14(18) Pw:2(2) AC:6 Xp:2""",
}


def bars(high=11, across=16):
    """cava needs music, which there is none of in the box: its bars, from a formula"""
    import math
    tall = [(math.sin(i * .9) * .28 + math.sin(i * .37 + 1) * .34 + .62) * high * (1.05 - i / across * .55) for i in range(across)]
    rows = []
    for y in range(high, 0, -1):
        step = "".join((" ▁▂▃▄▅▆▇█"[max(0, min(8, round((t - y + 1) * 8)))] * 2) + " " for t in tall)
        rows.append(("~r" if y > high * .72 else "~y" if y > high * .38 else "~g") + step + "~/")
    return "\n".join(rows)


DRAWN["cava"] = bars()
INK = {"/": "0", "r": "31", "g": "32", "y": "33", "b": "34", "m": "35", "c": "36", "G": "90", "B": "1", "V": "7"}

HOME = {
    "README.md": "# The garden book\n\nWhat grows here, and **who** waters it.\n\n- Moonroot, by the wall\n- Two kinds of *thyme*\n- A pear tree that thinks it is an oak\n\n> Water in the evening.\n",
    "note": "Meet the smith at dusk.\nBring the copper key,\nand the copper kettle.\n",
    "lantern.txt": "\n        _.._\n      .' .-'`     The road goes on,\n     /  /         under any moon,\n     |  |         and somebody left\n     \\  '.___.;   a lantern lit\n      '._  _.'    at every bend.\n         ``\n",
    "tales/lantern-keeper.txt": "The keeper lit the first lantern at noon.\nNobody asked why.\n" * 9,
    "tales/north/winter-road.txt": "One lantern for every mile, and snow between.\n" * 6,
    "tales/north/the-bear.txt": "It wanted the kettle, not us.\n" * 14,
    "tales/old-song.txt": "Lantern, lantern, who goes there?\nOnly the wind, and the wind does not care.\n",
    "maps/road.json": '{"from": "Harbour", "to": "Hill gate", "miles": 14, "inns": ["The Lamp", "Half a Goose"], "safe": true, "toll": null}',
    "maps/hills.png": "x" * 41000, "maps/coast.png": "x" * 87000,
    "garden/water.py": "from datetime import date\n\nTHIRST = {\"moonroot\": 1, \"pear\": 7}\n\n\ndef due(plant, last):\n    \"\"\"Is it time again?\"\"\"\n    days = (date.today() - last).days\n    return days >= THIRST[plant]\n",
    "garden/justfile": "# water whatever is thirsty\nwater:\n    @echo 'moonroot: done'\n\n# what is ripe\npick basket='1':\n    @echo {{basket}}\n",
    "garden/.envrc": "export SEASON=spring\n",
    "garden/beds.toml": "[moonroot]\nrow = 1\n\n[pear]\nrow = 4\n",
    "garden/notes.md": "# Beds\n\nTurn them in March.\n",
}


def home(folder):
    for name, text in HOME.items():
        path = f"{folder}/{name}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    git = ["git", "-C", folder + "/garden", "-c", "user.name=Robin", "-c", "user.email=robin@example.org"]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    for words in ("Beds and a watering plan", "Moonroot is thirstier than it looks"):
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", words], check=True)
    path = folder + "/garden/water.py"
    with open(path) as f:
        text = f.read()
    with open(path, "w") as f:
        f.write(text.replace('"pear": 7}', '"thyme": 3}'))


def box(tools, folder, etc, command):
    """The command, as if everything in `tools` were installed, for somebody called Robin"""
    say = "say() { printf '\\e[32m~ >\\e[0m %s\\n' \"$1\"; }; "
    return ["bwrap", "--overlay-src", "/usr", "--overlay-src", tools + "/usr", "--tmp-overlay", "/usr", "--symlink", "usr/bin", "/bin",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib", "/lib64", "--ro-bind", "/etc", "/etc", "--ro-bind", etc + "/passwd", "/etc/passwd",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/home", "--bind", folder, "/home/robin", "--unshare-all", "--uid", "1000", "--gid", "1000",
            "--hostname", "hollow", "--die-with-parent", "--clearenv", "--setenv", "HOME", "/home/robin", "--setenv", "USER", "robin", "--setenv", "PATH", "/usr/bin",
            "--setenv", "TERM", "xterm-256color", "--setenv", "LANG", "C.UTF-8", "--setenv", "SHELL", "/bin/bash", "--chdir", "/home/robin", "bash", "-c", say + command]


def screen_of(size):
    import pyte

    class Screen(pyte.Screen):
        def report_device_status(self, mode=0, **_):  # some ask in ways pyte has not heard of
            super().report_device_status(mode)

        def report_device_attributes(self, *_, **__):  # the answer would come too late, and be printed
            pass

        def select_graphic_rendition(self, *look, private=False):
            if not private:
                super().select_graphic_rendition(*look)

    return Screen(*size)


def drawn(text, screen):
    import pyte
    text = re.sub(r"~(.)", lambda m: "~" if m[1] == "~" else f"\x1b[{INK[m[1]]}m", text)
    pyte.Stream(screen).feed(text.replace("\n", "\r\n"))


def watch(command, screen, stream, wait, keys):
    pid, tty = pty.fork()
    if pid == 0:
        os.execvp(command[0], command)
    import fcntl
    import struct
    import termios
    fcntl.ioctl(tty, termios.TIOCSWINSZ, struct.pack("HHHH", screen.lines, screen.columns, 0, 0))
    screen.write_process_input = lambda data: os.write(tty, data.encode())  # answers to "where is the cursor?"
    begun = time.monotonic()
    while time.monotonic() - begun < wait:
        if keys and time.monotonic() - begun > wait * .5:
            os.write(tty, keys.encode())
            keys = ""
        if select.select([tty], [], [], .1)[0]:
            try:
                stream.feed(re.sub(rb"\x1b[_P^].*?\x1b\\", b"", os.read(tty, 65536), flags=re.S))
            except OSError:
                break
    finish(pid, tty)


def finish(pid, tty):
    """Ends it, and everything it started: that is in a world of its own, so its first process takes the rest along"""
    subprocess.run(["pkill", "-KILL", "-P", str(pid)])
    os.kill(pid, 9)
    until = time.monotonic() + 3
    while time.monotonic() < until and os.waitpid(pid, os.WNOHANG) == (0, 0):
        if select.select([tty], [], [], .1)[0]:  # it cannot leave before somebody has read its last words
            try:
                os.read(tty, 65536)
            except OSError:
                time.sleep(.05)
    os.close(tty)


NAMES = ["black", "red", "green", "brown", "blue", "magenta", "cyan", "white"]


def colour(c, bold):
    if c == "default":
        return None
    if c in NAMES:
        return NAMES.index(c)
    if c.startswith("bright"):
        return 8 + NAMES.index(c.removeprefix("bright").replace("yellow", "brown"))
    return "#" + c


def picture(screen, at):
    rows = []
    for y in range(at[1], min(at[1] + HIGH, screen.lines)):
        row = []
        for x in range(at[0], min(at[0] + WIDE, screen.columns)):
            c = screen.buffer[y][x]
            fg, bg = colour(c.fg, c.bold), colour(c.bg, False)
            look = [bg if c.reverse else fg, (fg if fg is not None else 7) if c.reverse else bg, int(c.bold)]
            if look[1] == "#000000":  # their own black on the terminal's: none is better
                look[1] = None
            if c.reverse and look[0] is None:
                look[0] = 0
            if c.data == "":
                continue
            if row and row[-1][1:] == look:
                row[-1][0] += c.data
            else:
                row.append([c.data, *look])
        while row and row[-1][2] is None and not row[-1][0].strip():
            row.pop()
        if row and row[-1][2] is None:
            row[-1][0] = row[-1][0].rstrip()
        rows.append(row)
    while rows and not rows[0]:
        rows.pop(0)
    while rows and not rows[-1]:
        rows.pop()
    return rows


def main():
    tools = os.path.realpath(sys.argv[1])
    sys.path += glob.glob(tools + "/usr/lib/python3*/site-packages")
    import pyte
    os.makedirs(ROOT + "/catalogue/samples", exist_ok=True)
    for pkg in sys.argv[2:] or [*SAMPLES, *DRAWN]:
        s = SAMPLES.get(pkg, {})
        screen = screen_of(s.get("size", (WIDE, 40)))
        if pkg in DRAWN:
            drawn(DRAWN[pkg], screen)
        else:
            with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as etc:
                home(folder)
                with open(etc + "/passwd", "w") as f:
                    f.write("root:x:0:0::/root:/bin/bash\nrobin:x:1000:1000:Robin:/home/robin:/bin/bash\n")
                watch(box(tools, folder, etc, s["run"]), screen, pyte.ByteStream(screen), s.get("wait", 1.5), s.get("keys", ""))
        rows = picture(screen, s.get("at", (0, 0)))
        with open(f"{ROOT}/catalogue/samples/{pkg}.json", "w") as f:
            f.write('{"rows": [\n' + ",\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n]}\n")
        print(f"---- {pkg}: {len(rows)} rows", flush=True)
        print("\n".join("".join(t[0] for t in r) for r in rows))


if __name__ == "__main__":
    main()
