# srt-sort-skill

A minimal Agent Skill for one job: sort SRT subtitle cues into chronological order without changing human-verified subtitle text or any original timecode.

The language model does **not** rewrite the SRT. The bundled Python script moves complete cue bodies deterministically, renumbers cue indices, and validates the result before writing the output.

## Install

Requires Node.js/npm for the installer and Python 3 to run the skill.

Interactive global install:

```bash
npx skills add taineng1919/srt-sort-skill --skill srt-sort -g
```

Non-interactive global install:

```bash
npx skills add taineng1919/srt-sort-skill --skill srt-sort -g -y
```

To target a specific supported agent, add `--agent`, for example:

```bash
npx skills add taineng1919/srt-sort-skill --skill srt-sort -g -y --agent codex
npx skills add taineng1919/srt-sort-skill --skill srt-sort -g -y --agent claude-code
```

After installation, ask the agent to sort an SRT by time, or invoke `srt-sort` if the agent supports explicit skill invocation.

## Direct script usage

```bash
python3 skills/srt-sort/scripts/sort_srt.py input.srt
```

Default output:

```text
input.sorted.srt
```

Specify a path with:

```bash
python3 skills/srt-sort/scripts/sort_srt.py input.srt -o output.srt
```

The script refuses to overwrite the input file.

## Safety model

Only two things may change:

1. cue order;
2. numeric SRT indices.

The following are treated as immutable:

- the complete original timecode line;
- every subtitle character, punctuation mark, space, and line break inside the cue payload.

Before writing the output, the script reparses it and verifies:

- cue count is unchanged;
- every original `timecode + subtitle payload` block still exists exactly once per original occurrence;
- output start times are in nondecreasing chronological order.

If parsing or validation fails, it exits with an error instead of attempting a repair.

## Requirements

- Python 3.10+ recommended (standard library only)
- No Python packages required

Supported input encodings: UTF-8, UTF-8 with BOM, UTF-16, and GB18030. The output uses the same detected encoding as the input.

## Test

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT
