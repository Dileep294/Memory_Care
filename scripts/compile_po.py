#!/usr/bin/env python
"""
Pure Python .po to .mo compiler for MemoryCare.
Generates standard GNU gettext binary catalogs without external dependencies.
"""
import struct
import sys
from pathlib import Path


def unescape(text):
    text = text.replace(r'\n', '\n')
    text = text.replace(r'\t', '\t')
    text = text.replace(r'\"', '\"')
    text = text.replace(r'\\', '\\')
    return text


def parse_po(po_file_path):
    with open(po_file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    entries = {}
    current_msgid = None
    current_msgstr = None
    collecting = None

    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            if current_msgid is not None and current_msgstr is not None:
                entries[unescape(current_msgid)] = unescape(current_msgstr)
                current_msgid = None
                current_msgstr = None
                collecting = None
            continue

        if line.startswith('msgid '):
            if current_msgid is not None and current_msgstr is not None:
                entries[unescape(current_msgid)] = unescape(current_msgstr)
            raw = line[6:].strip()
            if raw.startswith('"') and raw.endswith('"'):
                current_msgid = raw[1:-1]
            else:
                current_msgid = raw
            collecting = 'msgid'
            current_msgstr = None
        elif line.startswith('msgstr '):
            raw = line[7:].strip()
            if raw.startswith('"') and raw.endswith('"'):
                current_msgstr = raw[1:-1]
            else:
                current_msgstr = raw
            collecting = 'msgstr'
        elif line.startswith('"') and line.endswith('"'):
            content = line[1:-1]
            if collecting == 'msgid' and current_msgid is not None:
                current_msgid += content
            elif collecting == 'msgstr' and current_msgstr is not None:
                current_msgstr += content

    if current_msgid is not None and current_msgstr is not None:
        entries[unescape(current_msgid)] = unescape(current_msgstr)

    return entries


def generate_mo(entries, mo_file_path):
    # Sort by original string
    keys = sorted(entries.keys())
    num_strings = len(keys)

    # Offset calculations
    # Header: 7 ints * 4 bytes = 28 bytes
    # Original strings table: num_strings * 2 ints * 4 bytes = num_strings * 8 bytes
    # Translation strings table: num_strings * 2 ints * 4 bytes = num_strings * 8 bytes
    orig_table_offset = 28
    trans_table_offset = orig_table_offset + num_strings * 8
    strings_start_offset = trans_table_offset + num_strings * 8

    orig_table = []
    trans_table = []
    strings_data = bytearray()

    current_str_offset = strings_start_offset

    for key in keys:
        key_bytes = key.encode('utf-8') + b'\x00'
        orig_table.append((len(key_bytes) - 1, current_str_offset))
        strings_data.extend(key_bytes)
        current_str_offset += len(key_bytes)

    for key in keys:
        trans = entries[key]
        trans_bytes = trans.encode('utf-8') + b'\x00'
        trans_table.append((len(trans_bytes) - 1, current_str_offset))
        strings_data.extend(trans_bytes)
        current_str_offset += len(trans_bytes)

    # Header
    magic = 0x950412de
    version = 0
    hash_size = 0
    hash_offset = 0

    header = struct.pack(
        'Iiiiiii',
        magic,
        version,
        num_strings,
        orig_table_offset,
        trans_table_offset,
        hash_size,
        hash_offset,
    )

    orig_bytes = bytearray()
    for length, offset in orig_table:
        orig_bytes.extend(struct.pack('ii', length, offset))

    trans_bytes = bytearray()
    for length, offset in trans_table:
        trans_bytes.extend(struct.pack('ii', length, offset))

    with open(mo_file_path, 'wb') as f:
        f.write(header)
        f.write(orig_bytes)
        f.write(trans_bytes)
        f.write(strings_data)

    print(f"Compiled {mo_file_path} ({num_strings} entries)")


def main():
    base_dir = Path(__file__).resolve().parent.parent / 'locale'
    locales = ['as', 'hi', 'en']
    for loc in locales:
        po_path = base_dir / loc / 'LC_MESSAGES' / 'django.po'
        mo_path = base_dir / loc / 'LC_MESSAGES' / 'django.mo'
        if po_path.exists():
            entries = parse_po(po_path)
            generate_mo(entries, mo_path)


if __name__ == '__main__':
    main()
