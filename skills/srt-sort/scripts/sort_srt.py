#!/usr/bin/env python3
"""Safely sort SRT cues by start time without changing timecodes or subtitle text."""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

NEWLINE_RE = r"(?:\r\n|\r(?!\n)|(?<!\r)\n)"
BLOCK_SEPARATOR_RE = re.compile(NEWLINE_RE + r"[ \t]*" + NEWLINE_RE)
TIMECODE_RE = re.compile(
    r"^\s*(?P<start>\d{1,2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*"
    r"(?P<end>\d{1,2}:\d{2}:\d{2}[,.]\d{3})(?:\s+.*)?$"
)
INDEX_RE = re.compile(r"^\s*\d+\s*$")


class SrtError(ValueError):
    """Raised when the input is not safe to transform deterministically."""


@dataclass(frozen=True)
class Cue:
    original_position: int
    start_ms: int
    immutable_body: str  # Original timecode line + original subtitle payload.


def decode_srt(raw: bytes) -> tuple[str, str, bytes]:
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8"), "utf-8", b"\xef\xbb\xbf"
    if raw.startswith(b"\xff\xfe"):
        return raw[2:].decode("utf-16-le"), "utf-16-le", b"\xff\xfe"
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be"), "utf-16-be", b"\xfe\xff"

    for encoding in ("utf-8", "gb18030"):
        try:
            return raw.decode(encoding), encoding, b""
        except UnicodeDecodeError:
            continue
    raise SrtError(
        "Unsupported text encoding. Expected UTF-8, UTF-8 with BOM, UTF-16, or GB18030."
    )


def detect_newline(text: str) -> str:
    if "\r\n" in text:
        return "\r\n"
    if "\n" in text:
        return "\n"
    if "\r" in text:
        return "\r"
    return "\n"


def timestamp_to_ms(timestamp: str) -> int:
    normalized = timestamp.replace(",", ".")
    hours, minutes, seconds_fraction = normalized.split(":")
    seconds, milliseconds = seconds_fraction.split(".")
    return (
        ((int(hours) * 60 + int(minutes)) * 60 + int(seconds)) * 1000
        + int(milliseconds)
    )


def split_blocks(text: str) -> list[str]:
    stripped = text.strip("\r\n")
    if not stripped:
        raise SrtError("Input SRT is empty.")
    blocks = BLOCK_SEPARATOR_RE.split(stripped)
    if any(not block for block in blocks):
        raise SrtError("Input contains an empty subtitle block.")
    return blocks


def parse_cues(text: str) -> list[Cue]:
    cues: list[Cue] = []
    for position, block in enumerate(split_blocks(text)):
        lines = block.splitlines(keepends=True)
        if len(lines) < 2:
            raise SrtError(f"Block {position + 1} has fewer than two lines.")

        index_line = lines[0].rstrip("\r\n")
        if not INDEX_RE.fullmatch(index_line):
            raise SrtError(f"Block {position + 1} does not start with a numeric SRT index.")

        timecode_line = lines[1].rstrip("\r\n")
        match = TIMECODE_RE.fullmatch(timecode_line)
        if not match:
            raise SrtError(f"Block {position + 1} has an invalid SRT timecode line.")

        # Everything after the index is immutable and copied verbatim.
        immutable_body = "".join(lines[1:])
        cues.append(
            Cue(
                original_position=position,
                start_ms=timestamp_to_ms(match.group("start")),
                immutable_body=immutable_body,
            )
        )
    return cues


def render_sorted(cues: list[Cue], newline: str) -> str:
    ordered = sorted(cues, key=lambda cue: (cue.start_ms, cue.original_position))
    return (newline * 2).join(
        f"{new_index}{newline}{cue.immutable_body}"
        for new_index, cue in enumerate(ordered, start=1)
    ) + newline


def validate(original: list[Cue], rendered_text: str) -> None:
    output = parse_cues(rendered_text)

    if len(original) != len(output):
        raise SrtError(
            f"Validation failed: cue count changed ({len(original)} -> {len(output)})."
        )

    original_bodies = Counter(cue.immutable_body for cue in original)
    output_bodies = Counter(cue.immutable_body for cue in output)
    if original_bodies != output_bodies:
        raise SrtError("Validation failed: a timecode or subtitle payload changed.")

    starts = [cue.start_ms for cue in output]
    if starts != sorted(starts):
        raise SrtError("Validation failed: output is not sorted by start time.")


def default_output_path(input_path: Path) -> Path:
    return input_path.with_name(f"{input_path.stem}.sorted{input_path.suffix}")


def sort_srt(input_path: Path, output_path: Path | None = None) -> Path:
    if not input_path.is_file():
        raise SrtError(f"Input file not found: {input_path}")

    output_path = output_path or default_output_path(input_path)
    if input_path.resolve() == output_path.resolve():
        raise SrtError("Refusing to overwrite the input file.")

    raw = input_path.read_bytes()
    text, encoding, bom = decode_srt(raw)
    newline = detect_newline(text)
    original = parse_cues(text)
    rendered = render_sorted(original, newline)
    validate(original, rendered)

    # Preserve the source encoding and BOM.
    output_path.write_bytes(bom + rendered.encode(encoding))
    return output_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Sort SRT cues by start time. Subtitle text and original timecodes are "
            "treated as immutable; only cue order and numeric indices may change."
        )
    )
    parser.add_argument("input", type=Path, help="Input .srt file")
    parser.add_argument(
        "-o", "--output", type=Path, help="Output .srt file (default: <name>.sorted.srt)"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        output = sort_srt(args.input, args.output)
    except (OSError, SrtError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
