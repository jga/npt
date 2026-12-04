# BQRS plan settings

Where BQRS plans live, how they are numbered, and how their files are named. These settings are
for BQRS plans (see `bqrs.md`). Edit any section to fit this repository. This file is
project-owned: `copier update` never changes it.

## When these settings apply

They apply when BQRS plans are written and no other plan tool is in use. Another plan tool is in
use if any of these paths exists in the repository:

- `.specify/` (SpecKit)

If one exists, do not number or place BQRS plans with this file. Follow that tool's rules.

## Location

BQRS plans live in `journal/`.

## Numbering

Each new BQRS plan takes the next integer: the highest BQRS plan number in the location, plus one.
The first BQRS plan is 1. Read the numbers from the file names and compare them as numbers, not as
text. Never reuse a number. A BQRS plan that is dropped keeps its file and its number. Never
renumber a BQRS plan.

## Digits

4. Write the number with leading zeros to this width: 0001, 0002, 0003.

If the next number has more digits than this, stop and ask the owner. Do not mix widths. Changing
the width means renaming every BQRS plan and updating every link, in one change.

## File name

`<number>_<slug>.md`. The slug is 2 to 5 lowercase words that name the subject, joined by
underscores. Example: `0015_add_rate_limit.md`.
