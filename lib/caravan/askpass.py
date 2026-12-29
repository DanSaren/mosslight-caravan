#!/usr/bin/python3 -I
"""sudo starts this when it wants a password. It knocks at the terminal version, which asks, and hands the answer on."""
import os
import socket
import sys

with socket.socket(socket.AF_UNIX) as s:
    try:
        s.connect(os.environ["CARAVAN_DOOR"])
        with s.makefile("rb") as f:
            answer = f.readline()
    except (KeyError, OSError):
        sys.exit("The Caravan has gone.")
if not answer:
    sys.exit(1)  # nobody wanted to say
sys.stdout.buffer.write(answer)
