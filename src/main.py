import argparse
import logging
import os
import tkinter as tk
from tempfile import TemporaryDirectory
from tkinter import filedialog, messagebox, ttk

import utils

# TODO
# 1 - Actually write the ordering function
# 3 - Strikethrough feature
# 4 - Think about what to log. Right now, the only process being fully logged is the renaming
# 6 - After ordering, I need to reload games
# 7 - Submenu for ordering: A-Z, Z-A, divided and not divided by category
# 8 - Add requirements.txt and complete README 

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(utils.join_with_script_path("app.log"), encoding="utf-8"),
        logging.StreamHandler()
    ]
)

def rename_files(items):
    """
    Renames ISO files in the given directory based on their PARAM.SFO titles.
    """
    isos = [item for item in items if item["category"] == utils.SearchQueries.ISO]
    skipped = 0
    for index, iso in enumerate(isos):
        iso_path, file_name, directory = iso["path"], iso["name"], iso["directory"]

        if index:
            logging.info("==========================================")

        logging.info(f"Processing renaming for '{iso_path}'")

        try:
            with TemporaryDirectory() as temp_dir:
                sfo_path = utils.extract_sfo(iso_path, temp_dir)
                title = utils.parse_sfo(sfo_path, "TITLE")

            sanitized_title = utils.sanitize_filename(title)
            if not sanitized_title:
                raise ValueError("PARAM.SFO has no usable title")

            new_file_name = sanitized_title + utils.SearchQueries.ISO.value
            if new_file_name == file_name:
                continue

            new_iso_path = os.path.join(directory, new_file_name)
            same_path = os.path.normcase(iso_path) == os.path.normcase(new_iso_path)
            if not same_path and os.path.lexists(new_iso_path):
                raise FileExistsError(new_iso_path)
            os.rename(iso_path, new_iso_path)
            logging.info(f"Done! Renamed '{file_name}' to '{new_file_name}'")
        except Exception as e:
            utils.log_warning_with_error(f"Error renaming '{iso_path}', skipping", e)
            skipped += 1
    return skipped


class LibraryWindow:
    def __init__(self, root, library):
        self.root = root
        self.library = library
        root.title("PSP Manager")

        frame = ttk.Frame(root, padding=12)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        header = ttk.Frame(frame)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Current directory").grid(row=0, column=0, sticky="w")
        ttk.Label(header, text=library.path, wraplength=520).grid(row=1, column=0, sticky="w")
        self.count = ttk.Label(header)
        self.count.grid(row=2, column=0, sticky="w", pady=(6, 0))

        placeholder = tk.Canvas(header, width=144, height=80, background="#e8ebed",
                                highlightthickness=0)
        placeholder.create_text(72, 40, text="Image placeholder", fill="#50585d")
        placeholder.grid(row=0, column=1, rowspan=3, padx=(12, 0), sticky="ne")

        table = ttk.Frame(frame)
        table.grid(row=1, column=0, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        columns = ("#", "File name", "Source", "Category", "Date")
        self.tree = ttk.Treeview(table, columns=columns, show="headings", height=16)
        for name, width in zip(columns, (44, 320, 88, 140, 155)):
            self.tree.heading(name, text=name, anchor="w")
            self.tree.column(name, width=width, stretch=(name == "File name"))
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(xscrollcommand=horizontal.set)

        actions = ttk.Frame(frame)
        actions.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        for label, command in (("List", self.list_files), ("Rename", self.rename),
                               ("Order", self.order), ("Reload drive", self.reload)):
            ttk.Button(actions, text=label, command=command).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Exit", command=root.destroy).pack(side="right")
        self.list_files()

    def show_items(self, items):
        self.tree.delete(*self.tree.get_children())
        for index, item in enumerate(items, start=1):
            self.tree.insert("", "end", values=(index, item["name"], item["source"],
                             item["category_folder"] or "Uncategorized", item["date"]))
        self.count.configure(text=f"Total games/tools: {len(items)}")

    def list_files(self):
        self.show_items(self.library.items)

    def order(self):
        self.show_items(sorted(self.library.items, key=utils.sanitize_filename_ordering))

    def reload(self):
        try:
            if not os.path.isdir(self.library.path):
                raise FileNotFoundError(f"Directory '{self.library.path}' does not exist")
            self.library.items = self.library.load_directories()
        except OSError as error:
            messagebox.showerror("Reload drive", str(error), parent=self.root)
            return
        self.list_files()

    def rename(self):
        skipped = rename_files(self.library.items)
        self.reload()
        if skipped:
            messagebox.showwarning("Rename", f"Skipped {skipped} ISO(s). See app.log for details.",
                                   parent=self.root)

def main():
    parser = argparse.ArgumentParser(description="Manage your PSP library")
    parser.add_argument(
        "-i",
        "--input",
        help="Directory containing a PSP library (opens a folder picker if omitted)",
    )
    
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    path = args.input or filedialog.askdirectory(parent=root, title="Open PSP library",
                                                 mustexist=True)
    if not path:
        root.destroy()
        return
    try:
        if not os.path.isdir(path):
            raise FileNotFoundError(f"Directory '{path}' does not exist")
        library = utils.PSP(os.path.abspath(path))
    except OSError as error:
        messagebox.showerror("Open PSP library", str(error), parent=root)
        root.destroy()
        return
    LibraryWindow(root, library)
    root.deiconify()
    root.mainloop()


if __name__ == "__main__":
    main()
