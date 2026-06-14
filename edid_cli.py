#!/usr/bin/env python3

import os
import sys
import glob
from pathlib import Path

from edid_spoofer import get_serial_from_edid, spoof_edid, analyze_pattern

BANNER = r"""
  _____ ____ ___ ____    ____                   __
 | ____|  _ \_ _|  _ \  / ___| _ __   ___   ___/ _| ___ _ __
 |  _| | | | | || | | | \___ \| '_ \ / _ \ / _ \ |_ / _ \ '__|
 | |___| |_| | || |_| |  ___) | |_) | (_) | (_) |  _|  __/ |
 |_____|____/___|____/  |____/| .__/ \___/ \___/|_|  \___|_|
                              |_|
"""


def clear():
    os.system('cls' if os.name == 'nt' else 'clear')


def find_edid_files():
    patterns = ['*.bin', '*.edid', '*.dat']
    found = []
    for pat in patterns:
        found.extend(glob.glob(pat))
    return sorted(set(found))


def pick_input_file():
    files = find_edid_files()
    if not files:
        print("  No .bin / .edid / .dat files found in current directory.")
        path = input("  Enter path to EDID file: ").strip().strip('"')
        if not path:
            return None
        return path

    print("  Found EDID files:")
    for i, f in enumerate(files, 1):
        size = os.path.getsize(f)
        print(f"    [{i}] {f}  ({size} bytes)")
    print(f"    [{len(files) + 1}] Enter a custom path")
    print()

    choice = input("  Select file: ").strip()
    try:
        idx = int(choice)
        if 1 <= idx <= len(files):
            return files[idx - 1]
        elif idx == len(files) + 1:
            path = input("  Enter path to EDID file: ").strip().strip('"')
            return path if path else None
    except ValueError:
        if os.path.isfile(choice):
            return choice
    return None


def show_info(path):
    with open(path, 'rb') as f:
        data = f.read()
    info = get_serial_from_edid(data)

    print(f"\n  File:    {path}")
    print(f"  Size:    {len(data)} bytes")
    print(f"  Numeric: {info['numeric_serial']} (0x{info['numeric_serial']:08X})")
    if info['string_serial']:
        pattern = analyze_pattern(info['string_serial'])
        pattern_str = ''.join([
            'A' if p == 'upper' else
            'a' if p == 'lower' else
            '0' if p == 'digit' else
            '_' if p == 'space' else
            p[1] if isinstance(p, tuple) else '?'
            for p in pattern
        ])
        print(f"  String:  '{info['string_serial']}'  (pattern: {pattern_str})")
    else:
        print("  String:  Not present")
    print()


def prompt_output_path(input_path):
    default = str(Path(input_path).parent / 'edid_spoofed.bin')
    path = input(f"  Output file [{default}]: ").strip().strip('"')
    return path if path else default


def run_interactive():
    clear()
    print(BANNER)
    print("  Select an EDID file to work with:\n")

    input_path = pick_input_file()
    if not input_path or not os.path.isfile(input_path):
        print("  Invalid file. Exiting.")
        return

    while True:
        print("\n  ─────────────────────────────────")
        print(f"  Loaded: {input_path}")
        print("  ─────────────────────────────────")
        print("  [1] Show current serial info")
        print("  [2] Randomize string serial only")
        print("  [3] Randomize both serials")
        print("  [4] Set custom numeric serial")
        print("  [5] Set custom string serial")
        print("  [6] Set both custom serials")
        print("  [7] Change input file")
        print("  [0] Exit")
        print()

        choice = input("  > ").strip()

        if choice == '1':
            show_info(input_path)

        elif choice == '2':
            output = prompt_output_path(input_path)
            spoof_edid(input_path, output, randomize=True, randomize_numeric=False)

        elif choice == '3':
            output = prompt_output_path(input_path)
            spoof_edid(input_path, output, randomize=True, randomize_numeric=True)

        elif choice == '4':
            try:
                val = int(input("  Numeric serial (32-bit integer): ").strip())
            except ValueError:
                print("  Invalid number.")
                continue
            output = prompt_output_path(input_path)
            spoof_edid(input_path, output, numeric_serial=val)

        elif choice == '5':
            val = input("  String serial (max 12 chars): ").strip()
            if not val:
                print("  Empty string, skipping.")
                continue
            output = prompt_output_path(input_path)
            spoof_edid(input_path, output, string_serial=val)

        elif choice == '6':
            try:
                num = int(input("  Numeric serial (32-bit integer): ").strip())
            except ValueError:
                print("  Invalid number.")
                continue
            sstr = input("  String serial (max 12 chars): ").strip()
            if not sstr:
                print("  Empty string, skipping.")
                continue
            output = prompt_output_path(input_path)
            spoof_edid(input_path, output, numeric_serial=num, string_serial=sstr)

        elif choice == '7':
            print()
            input_path = pick_input_file()
            if not input_path or not os.path.isfile(input_path):
                print("  Invalid file. Exiting.")
                return

        elif choice == '0':
            print("  Bye.")
            return

        else:
            print("  Invalid option.")


if __name__ == '__main__':
    try:
        run_interactive()
    except KeyboardInterrupt:
        print("\n  Interrupted.")
        sys.exit(0)
