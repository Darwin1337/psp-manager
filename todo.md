# PSP Manager TODOs

## Platform support

- [ ] Run the CLI on macOS and Linux with the sample library and a mounted PSP drive. Windows has been tested with Python 3.14.5. The pinned dependencies require Python 3.10 or newer.
- [ ] Verify discovery on case-sensitive volumes. The scanner looks for `ISO` and `PSP/GAME` with that exact capitalization.
- [ ] Check whether **List** should use a consistent timestamp across platforms. ISO dates use creation time when available and fall back to modification time on macOS and Linux. Homebrew and PS1 folders use modification time.

## Rename

- [ ] Handle case-only renames on case-insensitive macOS and Linux volumes. The destination can appear to be an existing file even when it refers to the source ISO.
- [ ] Make the destination check and rename a single no-overwrite operation on macOS and Linux. Another process can create the destination after the current check, and the rename can then replace it.

**Rename** changes filenames in place and records successful renames in `src/app.log`. `git restore` can recover a tracked original file, and the renamed copy will still be present. For untracked ISOs, including files on a PSP drive outside the repository, use the log to rename them back.

## Ordering

**Order** prints one alphabetical preview across all sources and categories. The PSP game menu order is a separate task in the source TODOs below.

- [ ] Decide whether to sort number runs numerically. The current text sort puts `Game 10` before `Game 2`.
- [ ] Keep accented and non-Latin characters in the sort key. `Éclair` currently sorts under `C`, and a name written entirely in Japanese can get an empty sort key and appear first.
- [ ] Choose a consistent tie-breaker for identical sort keys. Names that differ only by case or punctuation keep their relative order from **List**, which can vary with platform-specific timestamps and filesystem enumeration.

## TODOs from the source

Copied from [src/main.py](src/main.py#L10).

```python
# TODO
# 1 - Actually write the ordering function
# 3 - Strikethrough feature
# 4 - Think about what to log. Right now, the only process being fully logged is the renaming
# 6 - After ordering, I need to reload games
# 7 - Submenu for ordering: A-Z, Z-A, divided and not divided by category
# 8 - Add requirements.txt and complete README
```
