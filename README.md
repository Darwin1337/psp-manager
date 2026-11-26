# psp-manager

List and rename PSP games and tools from the command line.

## Install

From the project folder, create a virtual environment.

```text
python -m venv .venv
```

Activate `.venv` in your shell, or replace `python` in the commands below with `.venv/bin/python` on macOS and Linux or `.\.venv\Scripts\python.exe` on Windows.

```text
python -m pip install -r requirements.txt
```

## Run

```text
python src/main.py -i "path/to/psp"
```

- `-i` / `--input` takes the path to your PSP drive or library folder.
- `-h` / `--help` shows command-line help.

Enter a number in the menu.

1. **List** shows games and tools, newest first.
2. **Rename** uses each ISO's embedded title to rename it in the same folder. If the new name is already taken, the ISO keeps its current name.
3. **Order** shows a single alphabetical preview across all categories.
4. **Reload drive** rescans the library.
5. **Exit** closes the script.

The script supports one level of category folders under `ISO` and `PSP/GAME`. Category names appear in the list.

## Tests

After installing the application requirements, run this from the repository root.

```text
python -B -m unittest discover -s tests -v
```

The suite uses temporary libraries and needs no PSP or additional dependencies.
The `-B` flag keeps Python bytecode caches out of the repository.

## Sample library

```text
python src/main.py -i sample-psp
```

`sample-psp` includes Minis and PSP ISOs with title metadata, placeholder homebrew and PS1 entries, and uncategorized items. Use a copy of the folder to test **Rename** and keep the original sample names.
