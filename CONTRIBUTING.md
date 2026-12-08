# Contributing

## Adding a checklist item
1. Add the item to `references/design-doc-checklist.md` with a good and a bad example.
2. Add a row to `KEYWORD_CHECKS` in `scripts/check_backend_design.py`: label, a list of regex signals, and how many must hit for OK.
3. Add the item to the sample design so it still scores 100.

## Adding a red flag
Add a tuple to `RED_FLAGS` with a regex, a message, a penalty (5 for a severe gap, 2 for a soft one) and a mode. Use `no-number` when the phrase is only a problem without a figure.

## Testing the checker
```sh
python -I scripts/check_backend_design.py scripts/examples/design.sample.md
python -I scripts/check_backend_design.py scripts/examples/design.bad.md
```
The sample must score 100 and the bad one must score under 30.

## Style
Plain words, no em or en dashes, no company or person names. Examples are written fresh.
