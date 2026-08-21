---
name: srt-sort
description: Safely reorder SRT subtitle cues into chronological order by start time while preserving every original timecode and all human-verified subtitle text exactly. Use when an SRT file has cues out of time order and no subtitle editing is allowed.
---

# SRT Safe Sort

Use this skill only to sort existing SRT cues by start time.

## Non-negotiable rules

- Subtitle text is human-verified and immutable.
- Original timecode lines are immutable.
- Never correct, rewrite, normalize, translate, merge, split, trim, or regenerate subtitle text.
- Never modify a cue's timecode.
- The only permitted changes are cue order and numeric SRT indices.
- Do not perform the reordering with the language model. Always run the bundled deterministic script.

## Procedure

1. Resolve this skill directory.
2. Run:

   `python3 "<skill-dir>/scripts/sort_srt.py" "<input.srt>"`

   Use `-o "<output.srt>"` only when a specific output path is needed.
3. Return the generated SRT file.
4. If the script exits with an error, report the error and stop. Do not repair or rewrite the SRT automatically.

The script performs a stable start-time sort, renumbers cues, then reparses the output and verifies that the multiset of original `timecode + subtitle payload` blocks is unchanged.
