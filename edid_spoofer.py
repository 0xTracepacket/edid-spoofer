#!/usr/bin/env python3

import sys
import struct
import random
import argparse
from pathlib import Path


def calculate_checksum(edid_data: bytearray) -> int:
    return (256 - (sum(edid_data[:127]) % 256)) % 256


def get_serial_from_edid(edid_data: bytes) -> dict:
    info = {}
    serial_bytes = edid_data[12:16]
    info['numeric_serial'] = struct.unpack('<I', serial_bytes)[0]
    info['string_serial'] = None

    for i in range(4):
        offset = 54 + (i * 18)
        descriptor = edid_data[offset:offset + 18]
        if descriptor[:5] == b'\x00\x00\x00\xff\x00':
            raw_text = descriptor[5:18]
            serial_str = raw_text.split(b'\x0a', 1)[0].decode('ascii', errors='ignore').strip()
            info['string_serial'] = serial_str
            info['string_serial_offset'] = offset
            break

    return info


def set_numeric_serial(edid_data: bytearray, serial: int) -> None:
    serial_bytes = struct.pack('<I', serial & 0xFFFFFFFF)
    edid_data[12:16] = serial_bytes


def set_string_serial(edid_data: bytearray, serial_str: str, offset: int = None,
                      preserve_format: bool = False) -> bool:
    if offset is None:
        for i in range(4):
            off = 54 + (i * 18)
            if edid_data[off:off + 5] == b'\x00\x00\x00\xff\x00':
                offset = off
                break

    if offset is not None:
        sanitized = ''.join(ch for ch in serial_str if 32 <= ord(ch) <= 126 and ch not in '\r\n')

        if preserve_format:
            existing = bytearray(edid_data[offset + 5:offset + 18])
            if 0x0A in existing:
                term = existing.index(0x0A)
                text_bytes = sanitized[:term].encode('ascii')
                existing[:term] = b' ' * term
                existing[:len(text_bytes)] = text_bytes
                serial_payload = bytes(existing)
            else:
                text_bytes = sanitized[:13].encode('ascii')
                serial_payload = text_bytes.ljust(13, b' ')
        else:
            serial_payload = (sanitized[:12] + '\n').ljust(13).encode('ascii')

        edid_data[offset + 5:offset + 18] = serial_payload
        return True

    return False


def analyze_pattern(serial: str) -> list:
    pattern = []
    for char in serial:
        if char.isupper():
            pattern.append('upper')
        elif char.islower():
            pattern.append('lower')
        elif char.isdigit():
            pattern.append('digit')
        elif char == ' ':
            pattern.append('space')
        else:
            pattern.append(('literal', char))
    return pattern


def generate_from_pattern(pattern: list) -> str:
    upper_chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    lower_chars = 'abcdefghijklmnopqrstuvwxyz'
    digit_chars = '0123456789'

    result = []
    for p in pattern:
        if p == 'upper':
            result.append(random.choice(upper_chars))
        elif p == 'lower':
            result.append(random.choice(lower_chars))
        elif p == 'digit':
            result.append(random.choice(digit_chars))
        elif p == 'space':
            result.append(' ')
        elif isinstance(p, tuple) and p[0] == 'literal':
            result.append(p[1])
        else:
            result.append(random.choice(upper_chars + digit_chars))

    return ''.join(result)


def generate_matching_numeric_serial(original: int) -> int:
    if original == 0:
        return random.randint(0, 9)

    num_digits = len(str(original))
    if num_digits == 1:
        return random.randint(1, 9)

    min_val = 10 ** (num_digits - 1)
    max_val = min((10 ** num_digits) - 1, 0xFFFFFFFF)
    return random.randint(min_val, max_val)


def generate_random_serial_string(original: str = None) -> str:
    if original and len(original) > 0:
        pattern = analyze_pattern(original)
        return generate_from_pattern(pattern)

    chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
    return ''.join(random.choice(chars) for _ in range(13))


def spoof_edid(input_path: str, output_path: str, numeric_serial: int = None,
               string_serial: str = None, randomize: bool = False,
               preserve_descriptor_format: bool = False,
               randomize_numeric: bool = True) -> None:
    with open(input_path, 'rb') as f:
        edid_data = bytearray(f.read())

    if len(edid_data) < 128:
        raise ValueError(f"EDID file too small: {len(edid_data)} bytes (minimum 128)")

    expected_header = b'\x00\xff\xff\xff\xff\xff\xff\x00'
    if edid_data[:8] != expected_header:
        print("Warning: EDID header doesn't match standard format")

    current_info = get_serial_from_edid(edid_data)
    print(f"Current numeric serial: {current_info['numeric_serial']} (0x{current_info['numeric_serial']:08X})")
    print(f"  Numeric digit count: {len(str(current_info['numeric_serial']))}")
    if current_info['string_serial']:
        print(f"Current string serial: '{current_info['string_serial']}'")
        pattern = analyze_pattern(current_info['string_serial'])
        pattern_str = ''.join([
            'A' if p == 'upper' else
            'a' if p == 'lower' else
            '0' if p == 'digit' else
            '_' if p == 'space' else
            p[1] if isinstance(p, tuple) else '?'
            for p in pattern
        ])
        print(f"  Detected pattern: '{pattern_str}' (A=upper, a=lower, 0=digit, _=space)")

    if randomize:
        if string_serial is None and current_info.get('string_serial'):
            string_serial = generate_random_serial_string(current_info.get('string_serial'))
        if numeric_serial is None and (randomize_numeric or not current_info.get('string_serial')):
            numeric_serial = generate_matching_numeric_serial(current_info['numeric_serial'])

    if numeric_serial is not None:
        set_numeric_serial(edid_data, numeric_serial)
        print(f"New numeric serial: {numeric_serial} (0x{numeric_serial:08X})")

    if string_serial is not None:
        if current_info.get('string_serial_offset'):
            set_string_serial(
                edid_data,
                string_serial,
                current_info['string_serial_offset'],
                preserve_format=preserve_descriptor_format
            )
            print(f"New string serial: '{string_serial}'")
        else:
            print("Warning: No serial string descriptor found in EDID, skipping string serial")

    edid_data[127] = calculate_checksum(edid_data)
    print(f"Checksum updated: 0x{edid_data[127]:02X}")

    if len(edid_data) >= 256:
        ext_checksum = (256 - (sum(edid_data[128:255]) % 256)) % 256
        edid_data[255] = ext_checksum
        print(f"Extension checksum updated: 0x{ext_checksum:02X}")

    with open(output_path, 'wb') as f:
        f.write(edid_data)

    print(f"\nModified EDID saved to: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description='EDID Serial Number Spoofer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  %(prog)s edid.bin                          # Randomize string serial
  %(prog)s edid.bin -r                       # Randomize both serials
  %(prog)s edid.bin -o custom.bin            # Save to custom filename
  %(prog)s edid.bin -n 12345678              # Set specific numeric serial
  %(prog)s edid.bin -s "MYSN12345678"        # Set specific string serial
  %(prog)s edid.bin -n 12345678 -s "CUSTOM"  # Set both serials
        '''
    )

    parser.add_argument('input', help='Input EDID binary file path')
    parser.add_argument('-o', '--output', help='Output file path (default: edid_spoofed.bin)')
    parser.add_argument('-n', '--numeric', type=int, help='New numeric serial number (32-bit integer)')
    parser.add_argument('-s', '--string', help='New serial string (max 12 chars)')
    parser.add_argument('-r', '--random', action='store_true', help='Randomize both string and numeric serials')
    parser.add_argument('--info', action='store_true', help='Display EDID serial info without modifying')
    parser.add_argument(
        '--preserve-descriptor-format',
        action='store_true',
        help='Preserve original descriptor terminator/padding bytes when writing string serial'
    )

    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)

    if args.info:
        with open(input_path, 'rb') as f:
            edid_data = f.read()
        info = get_serial_from_edid(edid_data)
        print(f"EDID File: {input_path}")
        print(f"File size: {len(edid_data)} bytes")
        print(f"Numeric serial: {info['numeric_serial']} (0x{info['numeric_serial']:08X})")
        if info['string_serial']:
            print(f"String serial: '{info['string_serial']}'")
        else:
            print("String serial: Not present")
        return

    output_path = args.output if args.output else str(input_path.parent / 'edid_spoofed.bin')

    implicit_string_random = (args.numeric is None and args.string is None and not args.random)
    randomize = args.random or implicit_string_random
    randomize_numeric = args.random

    try:
        spoof_edid(
            input_path=str(input_path),
            output_path=output_path,
            numeric_serial=args.numeric,
            string_serial=args.string,
            randomize=randomize,
            preserve_descriptor_format=args.preserve_descriptor_format,
            randomize_numeric=randomize_numeric
        )
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
