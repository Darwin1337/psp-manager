import logging
import re
import shutil
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_ISO = REPO_ROOT / "sample-psp" / "ISO" / "02MINIS" / "Sample Mini.iso"
EMBEDDED_ISO_NAME = "Sample PSP Mini.iso"

# The CLI configures logging at import time. Disable its setup so assertLogs can
# capture warnings without creating an app.log in the repository.
with (
    patch.object(sys, "path", [str(REPO_ROOT / "src"), *sys.path]),
    patch.object(logging, "FileHandler", return_value=logging.NullHandler()),
    patch.object(logging, "basicConfig"),
):
    import main
    import utils


class TemporaryLibraryTestCase(unittest.TestCase):
    def setUp(self):
        temporary_dir = TemporaryDirectory()
        self.addCleanup(temporary_dir.cleanup)
        self.library = Path(temporary_dir.name)

    def write_file(self, relative_path, contents=b""):
        path = self.library / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
        return path


class RenameTests(TemporaryLibraryTestCase):
    def copy_sample(self, filename):
        folder = self.library / "ISO" / "Minis"
        folder.mkdir(parents=True, exist_ok=True)
        return Path(shutil.copyfile(SAMPLE_ISO, folder / filename))

    def test_renames_to_embedded_title_in_same_folder_without_changing_bytes(self):
        source = self.copy_sample("Unrelated filename.iso")
        contents = source.read_bytes()

        main.rename_files(utils.PSP(str(self.library)).items)

        destination = source.with_name(EMBEDDED_ISO_NAME)
        self.assertEqual(list(source.parent.iterdir()), [destination])
        self.assertEqual(destination.read_bytes(), contents)

    def test_existing_destination_keeps_both_files_intact(self):
        source = self.copy_sample("Unrelated filename.iso")
        original_contents = source.read_bytes()
        destination_contents = b"Existing file with different contents"
        destination = self.write_file(
            f"ISO/Minis/{EMBEDDED_ISO_NAME}", destination_contents
        )
        # Pass only the source to isolate the collision from processing the occupant.
        items = [
            item for item in utils.PSP(str(self.library)).items
            if Path(item["path"]) == source
        ]
        self.assertEqual(len(items), 1)

        with self.assertLogs(level="WARNING") as logs:
            main.rename_files(items)

        self.assertIn(f"Error renaming '{source}', skipping", logs.records[-1].getMessage())
        self.assertEqual(set(source.parent.iterdir()), {source, destination})
        self.assertEqual(source.read_bytes(), original_contents)
        self.assertEqual(destination.read_bytes(), destination_contents)

    def test_skips_corrupt_iso_and_renames_next_valid_iso(self):
        corrupt_contents = b"This is not an ISO image"
        corrupt = self.write_file("ISO/Minis/01 corrupt.iso", corrupt_contents)
        valid = self.copy_sample("02 valid.iso")
        valid_contents = valid.read_bytes()
        items = sorted(utils.PSP(str(self.library)).items, key=lambda item: item["name"])

        with self.assertLogs(level="WARNING") as logs:
            main.rename_files(items)

        self.assertIn(f"Error renaming '{corrupt}', skipping", logs.records[-1].getMessage())
        destination = valid.with_name(EMBEDDED_ISO_NAME)
        self.assertEqual(set(valid.parent.iterdir()), {corrupt, destination})
        self.assertEqual(corrupt.read_bytes(), corrupt_contents)
        self.assertEqual(destination.read_bytes(), valid_contents)


class ListAndOrderTests(TemporaryLibraryTestCase):
    def setUp(self):
        super().setUp()
        for relative_path in (
            "ISO/alpha Loose.iso",
            "ISO/02Minis/Beta Mini.iso",
            "ISO/02Minis/Zulu Mini.iso",
            "ISO/03PSP/Charlie Game.ISO",
            "PSP/GAME/01Homebrew/Bravo Tool/EBOOT.PBP",
            "ISO/VIDEO/Movie.iso",
            "ISO/03PSP/Subcategory/Nested Game.iso",
            "ISO/03PSP/Notes.txt",
            "PSP/GAME/01Homebrew/Incomplete Tool/README.txt",
        ):
            self.write_file(relative_path)

        timestamps = {
            "ISO/alpha Loose.iso": 1_700_000_200,
            "ISO/02Minis/Beta Mini.iso": 1_700_000_050,
            "ISO/02Minis/Zulu Mini.iso": 1_700_000_400,
            "ISO/03PSP/Charlie Game.ISO": 1_700_000_100,
            "PSP/GAME/01Homebrew/Bravo Tool": 1_700_000_300,
        }

        def fixed_timestamp(path, _query):
            return timestamps.get(Path(path).relative_to(self.library).as_posix(), 0)

        # ISO dates can use filesystem birth times, which os.utime cannot set.
        with patch.object(utils, "get_creation_date", side_effect=fixed_timestamp):
            self.items = utils.PSP(str(self.library)).items

    def table_rows(self, action):
        output = StringIO()
        with redirect_stdout(output):
            action(self.items)
        header, _, *rows = output.getvalue().splitlines()
        self.assertEqual(
            re.split(r" {2,}", header.strip()),
            ["#", "File name", "Source", "Category", "Date"],
        )
        return [tuple(re.split(r" {2,}", row.strip())[1:4]) for row in rows]

    def test_scans_loose_and_categorized_items_and_skips_other_entries(self):
        self.assertCountEqual(
            [
                (item["name"], item["source"], item["category_folder"], item["category"])
                for item in self.items
            ],
            [
                ("alpha Loose.iso", "ISO", None, utils.SearchQueries.ISO),
                ("Beta Mini.iso", "ISO", "02Minis", utils.SearchQueries.ISO),
                ("Zulu Mini.iso", "ISO", "02Minis", utils.SearchQueries.ISO),
                ("Charlie Game.ISO", "ISO", "03PSP", utils.SearchQueries.ISO),
                ("Bravo Tool", "PSP/GAME", "01Homebrew", utils.SearchQueries.DIR),
            ],
        )

    def test_list_displays_items_newest_first(self):
        self.assertEqual(
            self.table_rows(main.list_files),
            [
                ("Zulu Mini.iso", "ISO", "02Minis"),
                ("Bravo Tool", "PSP/GAME", "01Homebrew"),
                ("alpha Loose.iso", "ISO", "Uncategorized"),
                ("Charlie Game.ISO", "ISO", "03PSP"),
                ("Beta Mini.iso", "ISO", "02Minis"),
            ],
        )

    def test_order_previews_one_alphabetical_list_without_changing_original_order(self):
        original_order = [item["name"] for item in self.items]

        self.assertEqual(
            self.table_rows(main.reorder_files),
            [
                ("alpha Loose.iso", "ISO", "Uncategorized"),
                ("Beta Mini.iso", "ISO", "02Minis"),
                ("Bravo Tool", "PSP/GAME", "01Homebrew"),
                ("Charlie Game.ISO", "ISO", "03PSP"),
                ("Zulu Mini.iso", "ISO", "02Minis"),
            ],
        )
        self.assertEqual([item["name"] for item in self.items], original_order)
