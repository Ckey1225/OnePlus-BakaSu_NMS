#!/usr/bin/env python3
"""Trim AnyKernel3 flashing output without touching the install logic.

- ui_print() in tools/ak3-core.sh writes a second bogus "ui_print" line for
  every message; Kernel Flasher shows it verbatim, doubling the log. Keep the
  standard single-line protocol and skip blank separator arguments.
- Compact the Magisk warning block in anykernel.sh.
- Replace the long upstream banner with the project name.
Run from the AnyKernel3 directory during packaging.
"""
import pathlib
import re
import sys

root = pathlib.Path.cwd()
ak3 = root / "tools" / "ak3-core.sh"
ak = root / "anykernel.sh"
banner = root / "banner"

old_fn = """ui_print() {
  until [ ! "$1" ]; do
    echo "ui_print $1
      ui_print" >> /proc/self/fd/$OUTFD;
    shift;
  done;
}"""
new_fn = """ui_print() {
  until [ ! "$1" ]; do
    case "$1" in
      *[![:space:]]*) echo "ui_print $1" >> /proc/self/fd/$OUTFD ;;
    esac;
    shift;
  done;
}"""

if not ak3.is_file() or not ak.is_file():
    sys.exit("clean-ak3: not in an AnyKernel3 directory")

text = ak3.read_text(encoding="utf-8")
if old_fn in text:
    ak3.write_text(text.replace(old_fn, new_fn, 1), encoding="utf-8")
elif "echo \"ui_print $1\" >> /proc/self/fd/$OUTFD;" not in text:
    sys.exit("clean-ak3: ak3-core.sh ui_print layout changed")

text = ak.read_text(encoding="utf-8")
# Drop blank separator ui_print calls (ui_print() also filters them at runtime).
text = re.sub(r'^\s*ui_print " "\s*$\n', "", text, flags=re.M)
# Short install line instead of the upstream brand line.
text = re.sub(
    r'ui_print "Start Installing The Kernel\.\.\."\n\s*ui_print "Powered By [^\n]*"',
    'ui_print "Installing Ckeykernel..."',
    text,
)
# Compact Magisk warning block, keep the volume-key logic identical.
start = text.find("if [ -d /data/adb/magisk ]")
end = text.find("\nfi", start) if start != -1 else -1
if start != -1 and end != -1:
    compact = """if [ -d /data/adb/magisk ] || [ -f /sbin/.magisk ]; then
    ui_print "Magisk residual files detected."
    ui_print "Vol Up: exit  |  Vol Down: continue"
    handle_input
    key_click="$KEY_RESULT"
    case "$key_click" in
        "KEY_VOLUMEUP") ui_print "Installation aborted."; exit 0 ;;
        "KEY_VOLUMEDOWN") ui_print "Continuing installation..." ;;
        *) ui_print "Unknown key input, exiting."; exit 1 ;;
    esac
fi"""
    text = text[:start] + compact + text[end + 3:]
ak.write_text(text, encoding="utf-8")

if banner.is_file():
    banner.write_text("Ckeykernel\n", encoding="utf-8")

print("clean-ak3: AnyKernel3 output trimmed")
