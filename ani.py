"""Assemble the Microsoft RIFF ACON container used by animated cursors."""
import struct


def chunk(name, payload):
    return name + struct.pack('<I', len(payload)) + payload + b'\0' * (len(payload) % 2)


def animated_cursor(frames, timings):
    if len(frames) != len(timings) or len(frames) < 2:
        raise ValueError('Each animated cursor frame needs a display duration')
    frame_count = len(frames)
    flags_use_icons = 1
    header = struct.pack('<9I', 36, frame_count, frame_count, 0, 0, 0, 0, timings[0], flags_use_icons)
    rate = struct.pack(f'<{frame_count}I', *timings)
    frame_list = b'fram' + b''.join(chunk(b'icon', frame) for frame in frames)
    contents = b'ACON' + chunk(b'anih', header) + chunk(b'rate', rate) + chunk(b'LIST', frame_list)
    return chunk(b'RIFF', contents)
