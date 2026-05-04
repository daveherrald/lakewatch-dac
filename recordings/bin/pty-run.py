#!/usr/bin/env python3
"""Run a command in a pseudo-tty so its colorized output survives a pipe.

Used by the recording shell function. Sets a wide tty (220 cols) so the
binary doesn't wrap its tables to a default 80 columns.
"""
import fcntl
import os
import pty
import struct
import sys
import termios


def main() -> None:
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp(sys.argv[1], sys.argv[1:])

    # Wide tty so the binary doesn't wrap its already-wide tables.
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 220, 0, 0))

    while True:
        try:
            data = os.read(fd, 4096)
        except OSError:
            break
        if not data:
            break
        try:
            os.write(1, data)
        except (BrokenPipeError, OSError):
            # Downstream pipe closed (e.g. `| head -N`). Stop quietly.
            break


if __name__ == "__main__":
    main()
