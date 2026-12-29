"""Who opens the door for the one part that runs as root (root/hand).

A window lets polkit ask: the desktop has something that puts the question on the screen. In a terminal there is no such
thing, and on a server no desktop either, so there sudo asks, through the terminal version: a job then carries the address
of its "door", a socket at which lib/caravan/askpass.py knocks. Whoever is root already needs neither."""
import os
import shutil

from .places import HAND, ROOT


def hand():
    """The copy that only root can change if install.sh put it there; sudo can also use the one that came along."""
    return HAND if os.access(HAND, os.X_OK) else ROOT + "/root/hand"


def command(door, args):
    """What to run, and with what added to the environment"""
    if os.getuid() == 0:
        return [hand(), *args], {}
    if door:
        # LC_ALL: so that jobs.REASONS understands what sudo says
        return ["sudo", "-A", "--", hand(), *args], {"SUDO_ASKPASS": ROOT + "/lib/caravan/askpass.py", "CARAVAN_DOOR": door, "LC_ALL": "C"}
    return ["pkexec", "--disable-internal-agent", HAND, *args], {}


def missing():
    """Why nothing can be installed from a terminal, or "" """
    return "" if os.getuid() == 0 or shutil.which("sudo") else "The Caravan asks for permission with sudo, and there is none here. As root: pacman -S sudo"
