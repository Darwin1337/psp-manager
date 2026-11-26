# psp-manager

List and rename PSP games and tools in a Tkinter desktop window.

## Install

Use Python with Tkinter installed. From the project folder, create a virtual environment.

```text
python -m venv .venv
```

Activate `.venv` in your shell, or replace `python` in the commands below with `.venv/bin/python` on macOS and Linux or `.\.venv\Scripts\python.exe` on Windows.

```text
python -m pip install -r requirements.txt
```

## Run

```text
python src/main.py
```

Choose your PSP drive or library folder in the folder picker. The window opens with the library listed newest first.

- `-i` / `--input` opens the given path directly.
- `-h` / `--help` shows command-line help.

1. **List** shows games and tools, newest first.
2. **Rename** uses each ISO's embedded title to rename it in the same folder. If the new name is already taken, the ISO keeps its current name.
3. **Order** shows a single alphabetical preview across all categories.
4. **Reload drive** rescans the library.
5. **Exit** closes the window.

The script supports one level of category folders under `ISO` and `PSP/GAME`. Category names appear in the list.

## Sample library

```text
python src/main.py -i sample-psp
```

`sample-psp` includes Minis and PSP ISOs with title metadata, placeholder homebrew and PS1 entries, and uncategorized items. Use a copy of the folder to test **Rename** and keep the original sample names.
