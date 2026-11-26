import os
import copy
import utils
import logging
import argparse
from tempfile import TemporaryDirectory

from tabulate import tabulate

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

def list_files(items):
    """
    Lists games/tools, sorted by creation/last modified date.
    """
    if len(items) == 0:
        return logging.warning("No games/tools were found")
        
    print(tabulate(
        [
            [
                index,
                item["name"],
                item["source"],
                item.get("category_folder") or "Uncategorized",
                item["date"],
            ]
            for index, item in enumerate(items, start=1)
        ],
        headers=["#", "File name", "Source", "Category", "Date"],
        disable_numparse=[3],
    ))

def rename_files(items):
    """
    Renames ISO files in the given directory based on their PARAM.SFO titles.
    """
    isos = [item for item in items if item["category"] == utils.SearchQueries.ISO]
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

def reorder_files(items):
    """
    Orders files alphabetically.
    """
    try:
        new_items = copy.deepcopy(items)
        new_items.sort(key=lambda item: utils.sanitize_filename_ordering(item))
        list_files(new_items)
    except Exception as e:
        utils.log_warning_with_error(f"Error ordering files alphabetically", e)

def main():
    """
    Main function to display a menu and handle user input.
    """
    parser = argparse.ArgumentParser(description="Manage your PSP library")
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Directory containg a known PSP structure",
    )
    
    args = parser.parse_args()
    input_dir = args.input
    
    if not os.path.isdir(input_dir):
        logging.error(f"Directory '{input_dir}' does not exist")
        return
      
    directory = utils.PSP(input_dir)

    while True:
        choice = utils.render_menu(
            [f"Current directory: {input_dir}", f"Total games/tools: {len(directory.items)}"],
            ["List", "Rename", "Order", "Reload drive", "Exit"]
        )
        
        if choice == "1":
            list_files(directory.items)
        elif choice == "2":
            rename_files(directory.items)
            directory.items = directory.load_directories()
        elif choice == "3":
            reorder_files(directory.items)
        elif choice == "4":
            directory.items = directory.load_directories()
        elif choice == "5":
            print("Exiting...")
            break
        else:
            print("Invalid choice. Please try again")
        
if __name__ == "__main__":
  try:
      main()
  except Exception as e:
      logging.error(e)
      exit()
