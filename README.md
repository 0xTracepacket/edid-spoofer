# EDID Serial Spoofer

A command-line tool for modifying serial numbers in EDID binary files. Parses the EDID structure, identifies both the numeric serial (bytes 12-15) and the string serial descriptor (tag `0xFF`), and writes new values while keeping checksums valid.

Randomized serials are pattern-aware -- the tool analyzes the character pattern of the original serial string (uppercase, lowercase, digit, literal) and generates a replacement that follows the same format, so the result looks plausible for the target device.

## Requirements

- Python 3.6+
- No external dependencies

## Quick Start

Double-click `setup.bat` to launch the interactive menu. It checks for Python automatically and drops you into a guided interface where you pick your EDID file and choose what to modify.

## Command-Line Usage

```
python edid_spoofer.py <input_file> [options]
```

### Options

| Flag | Description |
|------|-------------|
| `-o`, `--output` | Output file path (default: `edid_spoofed.bin` in same directory) |
| `-n`, `--numeric` | Set a specific numeric serial (32-bit integer) |
| `-s`, `--string` | Set a specific string serial (max 12 characters) |
| `-r`, `--random` | Randomize both the string and numeric serials |
| `--info` | Display current EDID serial info without modifying the file |
| `--preserve-descriptor-format` | Keep original terminator/padding bytes in the serial descriptor |

### Examples

```bash
# Inspect current serials
python edid_spoofer.py edid.bin --info

# Randomize the string serial (default behavior when no flags given)
python edid_spoofer.py edid.bin

# Randomize both string and numeric serials
python edid_spoofer.py edid.bin -r

# Set explicit values
python edid_spoofer.py edid.bin -n 12345678 -s "ABC123456789"

# Custom output path
python edid_spoofer.py edid.bin -o modified.bin
```

## How it works

EDID (Extended Display Identification Data) is a 128+ byte binary blob that monitors send to hosts to describe their capabilities. Bytes 12-15 hold a 32-bit numeric serial, and one of the four 18-byte descriptor blocks (starting at byte 54) can carry a human-readable serial string, identified by the tag `00 00 00 FF 00`.

The tool:

1. Reads the input EDID binary
2. Extracts the current numeric and string serials
3. Generates or applies new serial values
4. Recalculates the base block checksum (byte 127) and, if present, the extension block checksum (byte 255)
5. Writes the modified EDID to the output file

## Dumping your own EDID

You need a raw EDID binary (128 or 256 bytes) from the monitor/capture device you want to spoof. There are a few ways to get one:

### Option 1: DumpEDID (easiest)

Download [DumpEDID](https://www.nirsoft.net/utils/dump_edid.html) from NirSoft. Run it -- it lists every display device Windows knows about along with its EDID. Right-click the entry you want and export it as a raw binary file.

### Option 2: Windows registry

Windows stores the EDID blob for each connected display in the registry. Open `regedit` and navigate to:

```
HKLM\SYSTEM\CurrentControlSet\Enum\DISPLAY\<monitor_id>\<instance_id>\Device Parameters
```

The `EDID` value under `Device Parameters` is the raw 128/256-byte binary. Right-click it, export as binary, and strip the `.reg` header to get the raw bytes -- or use PowerShell:

```powershell
$path = "HKLM:\SYSTEM\CurrentControlSet\Enum\DISPLAY\<monitor_id>\<instance_id>\Device Parameters"
$edid = (Get-ItemProperty -Path $path).EDID
[System.IO.File]::WriteAllBytes("edid.bin", $edid)
```

Replace `<monitor_id>` and `<instance_id>` with the values matching your target display. You can browse the `DISPLAY` key to find them.

### Option 3: Linux

```bash
# Find your card/output
cat /sys/class/drm/card0-HDMI-A-1/edid > edid.bin
```

The path varies by output (`HDMI-A-1`, `DP-1`, etc.). Check `/sys/class/drm/` for available connectors.

### Verifying the dump

Once you have the file, verify it reads correctly:

```
python edid_spoofer.py edid.bin --info
```

If the tool prints the numeric and string serials without warnings, the dump is valid and ready to modify.

## License

MIT
