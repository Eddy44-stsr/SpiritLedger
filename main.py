
# SPIRITLEDGER
# STOCK AND SALES MANAGEMENT

import hashlib
import secrets
import getpass
from datetime import datetime
import json
from pathlib import Path
import shutil
import math


# FILE LOCATIONS
STOCK_FILE = Path(__file__).parent / "spiritledger_stock.json"
SALES_FILE = Path(__file__).parent / "spiritledger_sales.json"
CLOSE_FILE = Path(__file__).parent / "spiritledger_closings.json"
OWNER_FILE = Path(__file__).parent / "spiritledger_owner.json"
BACKUP_DIR = Path(__file__).parent / "backups"

# DEFAULT INVENTORY
DEFAULT_STOCK = {
    "Kenya Cane": {
        "bottle_size": 750,
        "purchase_price": 500,
        "selling_price": 650,
        "sealed_stock": 8
    },
    "Chrome Vodka": {
        "bottle_size": 750,
        "purchase_price": 600,
        "selling_price": 800,
        "sealed_stock": 12
    },
    "Gilbeys Gin": {
        "bottle_size": 750,
        "purchase_price": 550,
        "selling_price": 700,
        "sealed_stock": 8
    },
    "Persistence Test": {
        "bottle_size": 750,
        "purchase_price": 500,
        "selling_price": 650,
        "sealed_stock": 15
    }
}



# SAFE JSON SAVING
def save_json_safely(file_path, data):
    temp_path = file_path.with_suffix(file_path.suffix + ".tmp")

    try:
        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
            file.flush()

        temp_path.replace(file_path)

    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise


# SAVE STOCK
def save_stock(stock):
    save_json_safely(STOCK_FILE, stock)



# LOAD STOCK
def load_stock():
    if STOCK_FILE.exists():
        try:
            with open(STOCK_FILE, "r") as file:
                saved_stock = json.load(file)

            updated_stock = {}

            for product, details in DEFAULT_STOCK.items():
                if product in saved_stock:
                    saved_details = saved_stock[product]

                    if isinstance(saved_details, int):
                        updated_stock[product] = details.copy()
                        updated_stock[product]["sealed_stock"] = saved_details
                    else:
                        updated_stock[product] = saved_details.copy()
                else:
                    updated_stock[product] = details.copy()

            # Preserve products added later
            for product, details in saved_stock.items():
                if product not in updated_stock:
                    if isinstance(details, dict):
                        updated_stock[product] = details.copy()

            return updated_stock

        
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"CRITICAL: {STOCK_FILE.name} contains invalid JSON. "
                "The original file has been left untouched. "
                "Restore a valid backup before restarting SpiritLedger."
            ) from error


    return {
        name: details.copy()
        for name, details in DEFAULT_STOCK.items()
    }



# LOAD SALES
def load_sales():
    if not SALES_FILE.exists():
        return []

    try:
        with open(SALES_FILE, "r", encoding="utf-8") as file:
            sales = json.load(file)

    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"CRITICAL: {SALES_FILE.name} contains invalid JSON. "
            "The original file has been left untouched. "
            "Restore a valid backup before restarting SpiritLedger."
        ) from error

    if not isinstance(sales, list):
        raise RuntimeError(
            f"CRITICAL: {SALES_FILE.name} has an invalid data structure. "
            "Expected a list. The original file has been left untouched."
        )

    return sales





# SAVE SALES
def save_sales(sales):
    save_json_safely(SALES_FILE, sales)



def load_closings():
    if not CLOSE_FILE.exists():
        return []

    try:
        with open(CLOSE_FILE, "r", encoding="utf-8") as file:
            closings = json.load(file)

    except json.JSONDecodeError as error:
        raise RuntimeError(
            f"CRITICAL: {CLOSE_FILE.name} contains invalid JSON. "
            "The original file has been left untouched. "
            "Restore a valid backup before restarting SpiritLedger."
        ) from error

    if not isinstance(closings, list):
        raise RuntimeError(
            f"CRITICAL: {CLOSE_FILE.name} has an invalid data structure. "
            "Expected a list. The original file has been left untouched."
        )

    return closings




# SAVE CLOSINGS
def save_closings(closings):
    save_json_safely(CLOSE_FILE, closings)

# ==========================================
# SPIRITLEDGER BACKUP SYSTEM
# ==========================================

def create_backup(backup_type="manual"):

    BACKUP_DIR.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    backup_name = f"backup_{timestamp}"
    backup_path = BACKUP_DIR / backup_name

    backup_path.mkdir()

    # Save the latest in-memory stock before copying.
    save_stock(stock)

    # Ensure the business data files exist.
    if not SALES_FILE.exists():
        save_sales([])

    if not CLOSE_FILE.exists():
        save_closings([])

    files_to_backup = [
        STOCK_FILE,
        SALES_FILE,
        CLOSE_FILE
    ]

    # Include owner settings in the backup if available.
    if OWNER_FILE.exists():
        files_to_backup.append(OWNER_FILE)

    for source_file in files_to_backup:
        shutil.copy2(source_file, backup_path / source_file.name)

    backup_info = {
        "backup_name": backup_name,
        "backup_type": backup_type,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%H:%M:%S"),
        "files": [file.name for file in files_to_backup]
    }

    save_json_safely(
        backup_path / "backup_info.json",
        backup_info
    )

    print("\n========== BACKUP SUCCESSFUL ==========")
    print(f"Backup type: {backup_type.title()}")
    print(f"Backup name: {backup_name}")
    print(f"Location: {backup_path}")
    print(f"Files backed up: {len(files_to_backup)}")
    print("=======================================")

    return backup_path


def run_daily_automatic_backup():
    """Create one verified automatic backup per calendar day."""

    today = datetime.now().strftime("%Y-%m-%d")
    BACKUP_DIR.mkdir(exist_ok=True)

    # Do not create a new automatic backup if today's one already exists.
    for backup_folder in BACKUP_DIR.iterdir():
        if not backup_folder.is_dir() or not backup_folder.name.startswith("backup_"):
            continue

        info_file = backup_folder / "backup_info.json"

        if not info_file.exists():
            continue

        try:
            with open(info_file, "r", encoding="utf-8") as file:
                info = json.load(file)
        except (json.JSONDecodeError, OSError):
            continue

        if (
            isinstance(info, dict)
            and info.get("backup_type") == "automatic"
            and info.get("date") == today
        ):
            print("\nAutomatic daily backup already exists for today.")
            print(f"Using backup: {backup_folder.name}")
            return backup_folder

    # Confirm that the existing business records are readable before copying.
    try:
        with open(STOCK_FILE, "r", encoding="utf-8") as file:
            current_stock = json.load(file)
        with open(SALES_FILE, "r", encoding="utf-8") as file:
            current_sales = json.load(file)
        with open(CLOSE_FILE, "r", encoding="utf-8") as file:
            current_closings = json.load(file)

        if not isinstance(current_stock, dict):
            raise RuntimeError("Stock data must be a dictionary.")
        if not isinstance(current_sales, list):
            raise RuntimeError("Sales data must be a list.")
        if not isinstance(current_closings, list):
            raise RuntimeError("Closing data must be a list.")

    except (json.JSONDecodeError, OSError, RuntimeError) as error:
        print("\nWARNING: Automatic backup could not be created.")
        print("Your existing business files have not been changed by this backup attempt.")
        print(f"Reason: {error}")
        print("Create a manual backup or investigate the data files before trading.")
        return None

    try:
        print("\nCreating today's automatic safety backup...")
        return create_backup(backup_type="automatic")
    except Exception as error:
        print("\nWARNING: Automatic backup failed.")
        print(f"Reason: {error}")
        print("Please create a manual backup before continuing with business operations.")
        return None


def get_available_backups():

    if not BACKUP_DIR.exists():
        return []

    backups = [
        folder for folder in BACKUP_DIR.iterdir()
        if folder.is_dir()
        and folder.name.startswith("backup_")
    ]

    return sorted(backups, key=lambda folder: folder.name, reverse=True)


def view_backup_history():

    backups = get_available_backups()

    print("\n========== BACKUP HISTORY ==========")

    if not backups:
        print("No backups have been created yet.")
        return

    for number, backup in enumerate(backups, start=1):

        info_file = backup / "backup_info.json"

        if info_file.exists():
            with open(info_file, "r") as file:
                info = json.load(file)

            print(f"\n{number}. {info['backup_name']}")
            print(f"Date: {info['date']}")
            print(f"Time: {info['time']}")
            print(f"Files: {len(info['files'])}")

        else:
            print(f"\n{number}. {backup.name}")
            print("Backup information file is missing.")

    print("\n====================================")



def restore_backup():

    global stock

    backups = get_available_backups()

    print("\n========== RESTORE BACKUP ==========")

    if not backups:
        print("No backups are available to restore.")
        return

    for number, backup in enumerate(backups, start=1):
        print(f"{number}. {backup.name}")

    selection = get_integer("\nChoose backup number to restore: ")

    if selection < 1 or selection > len(backups):
        print("ERROR: Invalid backup selection.")
        return

    selected_backup = backups[selection - 1]

    required_files = [
        "spiritledger_stock.json",
        "spiritledger_sales.json",
        "spiritledger_closings.json"
    ]

    # Validate the selected backup.
    try:
        with open(selected_backup / required_files[0], "r", encoding="utf-8") as file:
            backup_stock = json.load(file)

        with open(selected_backup / required_files[1], "r", encoding="utf-8") as file:
            backup_sales = json.load(file)

        with open(selected_backup / required_files[2], "r", encoding="utf-8") as file:
            backup_closings = json.load(file)

        if not isinstance(backup_stock, dict):
            print("ERROR: Backup stock data must be a dictionary.")
            return

        if not isinstance(backup_sales, list):
            print("ERROR: Backup sales data must be a list.")
            return

        if not isinstance(backup_closings, list):
            print("ERROR: Backup closing data must be a list.")
            return

    except (json.JSONDecodeError, OSError, KeyError) as error:
        print(f"ERROR: Backup is damaged or incomplete: {error}")
        return

    print("\nWARNING: Restoring will replace current:")
    print("- Stock records")
    print("- Sales records")
    print("- Closing records")
    print("\nYour current owner PIN will NOT be changed.")

    confirmation = input("\nType RESTORE to confirm: ").strip()

    if confirmation != "RESTORE":
        print("Restore cancelled. No data was changed.")
        return

    # Create safety backup.
    print("\nCreating safety backup before restoration...")

    try:
        safety_backup_path = create_backup()

        if not safety_backup_path:
            raise RuntimeError("Safety backup did not return a location.")

        for filename in required_files:
            if not (safety_backup_path / filename).exists():
                raise RuntimeError(
                    f"Safety backup is missing {filename}"
                )

    except Exception as error:
        print("\nCRITICAL: Safety backup failed!")
        print("Restoration has been cancelled.")
        print(f"Reason: {error}")
        return

    # Prepare temporary copies before changing live records.
    project_folder = Path(__file__).parent

    restore_staged = {}
    rollback_staged = {}

    try:
        for filename in required_files:

            destination = project_folder / filename

            restore_temp = destination.with_name(
                f"{destination.name}.{selected_backup.name}.restore.tmp"
            )

            rollback_temp = destination.with_name(
                f"{destination.name}.{safety_backup_path.name}.rollback.tmp"
            )

            if restore_temp.exists() or rollback_temp.exists():
                raise FileExistsError(
                    f"Temporary restoration file already exists for {filename}"
                )

            shutil.copy2(
                selected_backup / filename,
                restore_temp
            )

            shutil.copy2(
                safety_backup_path / filename,
                rollback_temp
            )

            restore_staged[filename] = restore_temp
            rollback_staged[filename] = rollback_temp

    except Exception as error:
        print("\nERROR: Could not prepare restoration files.")
        print("No live business records have been replaced.")
        print(f"Reason: {error}")

        for temp_file in list(restore_staged.values()) + list(rollback_staged.values()):
            if temp_file.exists():
                temp_file.unlink()

        return

    # Replace live files and reload restored stock.
    try:
        for filename in required_files:

            destination = project_folder / filename

            restore_staged[filename].replace(destination)

        restored_stock = load_stock()
        save_stock(restored_stock)
        stock = restored_stock

    except Exception as error:
        print("\nCRITICAL: Restoration failed!")
        print(f"Reason: {error}")
        print("Attempting to recover the previous business records...")

        try:
            # Recover all three original files.
            for filename in required_files:

                destination = project_folder / filename

                rollback_staged[filename].replace(destination)

            stock = load_stock()

            print("\nROLLBACK SUCCESSFUL!")
            print("Previous stock, sales and closing records recovered.")

        except Exception as rollback_error:
            print("\nCRITICAL: AUTOMATIC ROLLBACK FAILED!")
            print("Do not continue using SpiritLedger.")
            print(f"Recovery error: {rollback_error}")
            print(f"Your safety backup is located at: {safety_backup_path}")

        finally:
            for temp_file in list(restore_staged.values()) + list(rollback_staged.values()):
                if temp_file.exists():
                    temp_file.unlink()

        return

    # Remove unused temporary files.
    finally:
        for temp_file in list(restore_staged.values()) + list(rollback_staged.values()):
            if temp_file.exists():
                temp_file.unlink()

    print("\n========== RESTORE SUCCESSFUL ==========")
    print(f"Restored from: {selected_backup.name}")
    print("Stock, sales and closings have been restored.")
    print("Your current owner PIN has been preserved.")
    print("========================================")




# ==========================================
# OPTION 20: READ-ONLY DATA INTEGRITY CHECK
# ==========================================

def run_data_integrity_check():

    print("\n========== DATA INTEGRITY CHECK ==========")
    print("READ-ONLY: No business records will be changed.")
    print("------------------------------------------")

    errors = []
    warnings = []
    passed_checks = 0

    def add_pass(message):
        nonlocal passed_checks
        passed_checks += 1
        print(f"[PASS] {message}")

    def add_warning(message):
        warnings.append(message)
        print(f"[WARNING] {message}")

    def add_error(message):
        errors.append(message)
        print(f"[ERROR] {message}")

    def is_valid_number(value):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return False

        try:
            return math.isfinite(value)
        except (OverflowError, TypeError):
            return False

    def read_data_file(file_path, expected_type, label):
        if not file_path.exists():
            add_warning(
                f"{file_path.name} is missing. {label} data may not yet have been saved."
            )
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = json.load(file)

        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as error:
            add_error(f"{file_path.name} cannot be read: {error}")
            return None

        if not isinstance(data, expected_type):
            add_error(
                f"{file_path.name} has the wrong top-level structure. "
                f"Expected {expected_type.__name__}."
            )
            return None

        add_pass(f"{file_path.name} is readable and has the correct top-level structure.")
        return data

    # Read the original files directly. Do not use loaders that may migrate data.
    raw_stock = read_data_file(STOCK_FILE, dict, "Stock")
    sales = read_data_file(SALES_FILE, list, "Sales")
    closings = read_data_file(CLOSE_FILE, list, "Closing")

    # STOCK CHECKS
    if raw_stock is not None:
        product_names = set()
        total_opened_bottles = 0

        for product_name, product in raw_stock.items():

            if not isinstance(product_name, str) or not product_name.strip():
                add_error("Stock contains a blank or invalid product name.")
                continue

            product_names.add(product_name)

            if not isinstance(product, dict):
                add_error(f"{product_name}: product record must be a dictionary.")
                continue

            required_fields = [
                "bottle_size",
                "purchase_price",
                "selling_price",
                "sealed_stock"
            ]

            missing_fields = [
                field for field in required_fields
                if field not in product
            ]

            if missing_fields:
                add_error(
                    f"{product_name}: missing stock fields: {', '.join(missing_fields)}."
                )
                continue

            product_valid = True

            for field in ["bottle_size", "purchase_price", "selling_price", "sealed_stock"]:
                value = product[field]

                if (
                    not is_valid_number(value)
                ):
                    add_error(f"{product_name}: {field} must be a valid number.")
                    product_valid = False
                elif value < 0:
                    add_error(f"{product_name}: {field} cannot be negative.")
                    product_valid = False

            if product_valid:
                if product["bottle_size"] <= 0:
                    add_error(f"{product_name}: bottle_size must be greater than zero.")
                if not isinstance(product["sealed_stock"], int) or isinstance(product["sealed_stock"], bool):
                    add_error(f"{product_name}: sealed_stock must be a whole number.")
                else:
                    add_pass(f"{product_name}: core stock figures are valid.")

            allow_pours = product.get("allow_pours", False)
            if not isinstance(allow_pours, bool):
                add_error(f"{product_name}: allow_pours must be True or False.")

            portions = product.get("portions", {})
            if not isinstance(portions, dict):
                add_error(f"{product_name}: portions must be a dictionary.")
            else:
                for portion_name, portion in portions.items():
                    if not isinstance(portion, dict):
                        add_error(f"{product_name}: portion '{portion_name}' must be a dictionary.")
                        continue

                    portion_ml = portion.get("ml")
                    portion_price = portion.get("price")

                    if (
                        not isinstance(portion_ml, int)
                        or isinstance(portion_ml, bool)
                        or portion_ml <= 0
                    ):
                        add_error(f"{product_name}: portion '{portion_name}' has an invalid ml value.")
                    elif is_valid_number(product.get("bottle_size")) and portion_ml > product["bottle_size"]:
                        add_error(f"{product_name}: portion '{portion_name}' exceeds bottle size.")

                    if not is_valid_number(portion_price) or portion_price <= 0:
                        add_error(f"{product_name}: portion '{portion_name}' has an invalid selling price.")

            opened_bottles = product.get("opened_bottles", [])
            if not isinstance(opened_bottles, list):
                add_error(f"{product_name}: opened_bottles must be a list.")
                continue

            seen_bottle_ids = set()

            for bottle in opened_bottles:
                total_opened_bottles += 1

                if not isinstance(bottle, dict):
                    add_error(f"{product_name}: an opened-bottle record is not a dictionary.")
                    continue

                bottle_id = bottle.get("bottle_id")
                remaining_ml = bottle.get("remaining_ml")

                if not isinstance(bottle_id, int) or isinstance(bottle_id, bool) or bottle_id <= 0:
                    add_error(f"{product_name}: an opened bottle has an invalid bottle ID.")
                elif bottle_id in seen_bottle_ids:
                    add_error(f"{product_name}: duplicate opened bottle ID #{bottle_id}.")
                else:
                    seen_bottle_ids.add(bottle_id)

                if not is_valid_number(remaining_ml):
                    add_error(f"{product_name}: opened bottle #{bottle_id} has invalid remaining_ml.")
                elif remaining_ml < 0:
                    add_error(f"{product_name}: opened bottle #{bottle_id} has negative liquid.")
                elif is_valid_number(product.get("bottle_size")) and remaining_ml > product["bottle_size"]:
                    add_error(f"{product_name}: opened bottle #{bottle_id} exceeds full bottle size.")

        add_pass(
            f"Stock scan completed: {len(raw_stock)} product record(s), "
            f"{total_opened_bottles} opened bottle(s) examined."
        )

    # SALES CHECKS
    if sales is not None:
        seen_sale_ids = set()

        required_sale_fields = [
            "sale_id", "product", "sale_type", "quantity",
            "revenue", "cost", "profit", "payment_method", "date", "time"
        ]

        for index, sale in enumerate(sales, start=1):

            if not isinstance(sale, dict):
                add_error(f"Sales record #{index} is not a dictionary.")
                continue

            missing = [field for field in required_sale_fields if field not in sale]
            if missing:
                add_error(
                    f"Sales record #{index} is missing: {', '.join(missing)}."
                )
                continue

            sale_id = sale["sale_id"]

            if not isinstance(sale_id, int) or isinstance(sale_id, bool) or sale_id <= 0:
                add_error(f"Sales record #{index} has an invalid sale ID.")
            elif sale_id in seen_sale_ids:
                add_error(f"Duplicate sale ID #{sale_id}.")
            else:
                seen_sale_ids.add(sale_id)

            if not isinstance(sale["product"], str) or not sale["product"].strip():
                add_error(f"Sale ID {sale_id}: product name is invalid.")
            elif raw_stock is not None and sale["product"] not in raw_stock:
                add_warning(
                    f"Sale ID {sale_id} refers to '{sale['product']}', "
                    "which is not currently in stock records."
                )

            if sale["sale_type"] not in ["sealed", "portion"]:
                add_error(f"Sale ID {sale_id}: unknown sale type '{sale['sale_type']}'.")

            if (
                not isinstance(sale["quantity"], int)
                or isinstance(sale["quantity"], bool)
                or sale["quantity"] <= 0
            ):
                add_error(f"Sale ID {sale_id}: quantity must be a positive whole number.")

            if sale["payment_method"] not in ["Cash", "M-Pesa"]:
                add_error(f"Sale ID {sale_id}: payment method is invalid.")

            if not isinstance(sale["date"], str) or not sale["date"]:
                add_error(f"Sale ID {sale_id}: date is missing or invalid.")

            if not isinstance(sale["time"], str) or not sale["time"]:
                add_error(f"Sale ID {sale_id}: time is missing or invalid.")

            money_fields_valid = True
            for field in ["revenue", "cost", "profit"]:
                if not is_valid_number(sale[field]) or sale[field] < 0:
                    add_error(f"Sale ID {sale_id}: {field} must be a valid non-negative number.")
                    money_fields_valid = False

            if money_fields_valid:
                expected_profit = sale["revenue"] - sale["cost"]
                if not math.isclose(
                    sale["profit"], expected_profit, rel_tol=0, abs_tol=0.02
                ):
                    add_error(
                        f"Sale ID {sale_id}: recorded profit does not match revenue minus cost."
                    )

        add_pass(f"Sales scan completed: {len(sales)} sales record(s) examined.")

    # DAILY CLOSING CHECKS
    if closings is not None:
        seen_closing_ids = set()
        seen_closing_dates = set()

        closing_money_fields = [
            "expected_cash", "actual_cash", "cash_difference",
            "expected_mpesa", "actual_mpesa", "mpesa_difference",
            "total_expected", "total_actual", "total_difference"
        ]

        required_closing_fields = [
            "closing_id", "date", "time", "transactions"
        ] + closing_money_fields

        for index, closing in enumerate(closings, start=1):

            if not isinstance(closing, dict):
                add_error(f"Closing record #{index} is not a dictionary.")
                continue

            missing = [
                field for field in required_closing_fields
                if field not in closing
            ]

            if missing:
                add_error(
                    f"Closing record #{index} is missing: {', '.join(missing)}."
                )
                continue

            closing_id = closing["closing_id"]

            if (
                not isinstance(closing_id, int)
                or isinstance(closing_id, bool)
                or closing_id <= 0
            ):
                add_error(f"Closing record #{index} has an invalid closing ID.")
            elif closing_id in seen_closing_ids:
                add_error(f"Duplicate closing ID #{closing_id}.")
            else:
                seen_closing_ids.add(closing_id)

            closing_date = closing["date"]
            if not isinstance(closing_date, str) or not closing_date:
                add_error(f"Closing ID {closing_id}: date is missing or invalid.")
            elif closing_date in seen_closing_dates:
                add_error(
                    f"More than one closing exists for date {closing_date}."
                )
            else:
                seen_closing_dates.add(closing_date)

            if not isinstance(closing["time"], str) or not closing["time"]:
                add_error(f"Closing ID {closing_id}: time is missing or invalid.")

            transactions = closing["transactions"]
            if (
                not isinstance(transactions, int)
                or isinstance(transactions, bool)
                or transactions < 0
            ):
                add_error(f"Closing ID {closing_id}: transactions must be a non-negative whole number.")

            values_valid = True
            for field in closing_money_fields:
                value = closing[field]
                if not is_valid_number(value):
                    add_error(f"Closing ID {closing_id}: {field} is not a valid number.")
                    values_valid = False

            if values_valid:
                checks = [
                    ("cash_difference", closing["actual_cash"] - closing["expected_cash"]),
                    ("mpesa_difference", closing["actual_mpesa"] - closing["expected_mpesa"]),
                    ("total_expected", closing["expected_cash"] + closing["expected_mpesa"]),
                    ("total_actual", closing["actual_cash"] + closing["actual_mpesa"]),
                    ("total_difference", closing["total_actual"] - closing["total_expected"])
                ]

                for field, calculated_value in checks:
                    if not math.isclose(
                        closing[field], calculated_value, rel_tol=0, abs_tol=0.02
                    ):
                        add_error(
                            f"Closing ID {closing_id}: {field} does not match its calculated value."
                        )

            corrections = closing.get("corrections", [])
            if not isinstance(corrections, list):
                add_error(f"Closing ID {closing_id}: corrections must be a list.")
            else:
                for correction_number, correction in enumerate(corrections, start=1):
                    if not isinstance(correction, dict):
                        add_error(
                            f"Closing ID {closing_id}: correction #{correction_number} is invalid."
                        )
                    elif not all(
                        field in correction
                        for field in ["date", "time", "reason", "previous_values", "corrected_values"]
                    ):
                        add_error(
                            f"Closing ID {closing_id}: correction #{correction_number} is incomplete."
                        )

        add_pass(f"Closing scan completed: {len(closings)} closing record(s) examined.")

    # FINAL SUMMARY
    print("\n========== INTEGRITY SUMMARY ==========")
    print(f"Checks passed: {passed_checks}")
    print(f"Warnings: {len(warnings)}")
    print(f"Errors: {len(errors)}")

    if errors:
        print("\nRESULT: PROBLEMS FOUND")
        print("Do not ignore the errors. Create a backup and investigate before changing records.")
    elif warnings:
        print("\nRESULT: REVIEW RECOMMENDED")
        print("No critical structural errors were detected, but review the warnings.")
    else:
        print("\nRESULT: ALL CHECKS PASSED")
        print("No problems were detected by this integrity scan.")

    print("\nIMPORTANT: This checker has not modified any business data.")
    print("======================================")



def hash_owner_pin(pin, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode(),
        bytes.fromhex(salt),
        200000
    ).hex()


def load_owner_settings():
    if not OWNER_FILE.exists():
        return None

    with open(OWNER_FILE, "r") as file:
        return json.load(file)


def save_owner_settings(settings):
    with open(OWNER_FILE, "w") as file:
        json.dump(settings, file, indent=4)


def verify_owner_pin():

    settings = load_owner_settings()

    # FIRST-TIME OWNER PIN SETUP
    if settings is None:

        print("\n====== OWNER PIN SETUP ======")
        print("Create your private owner PIN.")
        print("Use 4 to 12 digits.")

        while True:
            pin = getpass.getpass("Create owner PIN: ")

            if not pin.isdigit() or not 4 <= len(pin) <= 12:
                print("PIN must contain 4 to 12 digits.")
                continue

            confirm_pin = getpass.getpass("Confirm owner PIN: ")

            if pin != confirm_pin:
                print("PINs do not match. Try again.")
                continue

            break

        salt = secrets.token_hex(16)

        settings = {
            "salt": salt,
            "pin_hash": hash_owner_pin(pin, salt)
        }

        save_owner_settings(settings)

        print("Owner PIN created successfully.")
        return True

    # EXISTING OWNER PIN VERIFICATION
    print("\n====== OWNER VERIFICATION ======")

    for attempt in range(3):

        pin = getpass.getpass("Enter owner PIN: ")

        entered_hash = hash_owner_pin(pin, settings["salt"])

        if secrets.compare_digest(
            entered_hash,
            settings["pin_hash"]
        ):
            print("Owner verification successful.")
            return True

        remaining = 2 - attempt

        if remaining > 0:
            print(f"Incorrect PIN. Attempts remaining: {remaining}")

    print("Access denied. Owner verification failed.")
    return False



# OWNER-ONLY CLOSING CORRECTION
def correct_closing():
    closings = load_closings()

    if not closings:
        print("\nNo closing records are available to correct.")
        return

    print("\n========== OWNER CLOSING CORRECTION ==========")
    for closing in sorted(
        closings, key=lambda item: item["closing_id"], reverse=True
    ):
        print(
            f"ID {closing['closing_id']} | {closing['date']} "
            f"| Actual: KSh {closing['total_actual']:.2f}"
        )

    closing_id = get_integer("\nEnter the Closing ID to correct: ")
    selected_closing = next(
        (
            item for item in closings
            if item["closing_id"] == closing_id
        ),
        None
    )

    if selected_closing is None:
        print("ERROR: Closing ID not found.")
        return

    print("\nSELECTED CLOSING")
    print(f"Closing ID: {selected_closing['closing_id']}")
    print(f"Date: {selected_closing['date']}")
    print(f"Expected Cash: KSh {selected_closing['expected_cash']:.2f}")
    print(f"Current Actual Cash: KSh {selected_closing['actual_cash']:.2f}")
    print(f"Expected M-Pesa: KSh {selected_closing['expected_mpesa']:.2f}")
    print(f"Current Actual M-Pesa: KSh {selected_closing['actual_mpesa']:.2f}")
    print(f"Current Difference: KSh {selected_closing['total_difference']:.2f}")

    reason = input("\nReason for this correction: ").strip()
    if not reason:
        print("ERROR: A correction reason is required. Nothing was changed.")
        return

    while True:
        corrected_cash = get_integer("Enter corrected actual cash: KSh ")
        if corrected_cash >= 0:
            break
        print("Amount cannot be negative.")

    while True:
        corrected_mpesa = get_integer("Enter corrected actual M-Pesa: KSh ")
        if corrected_mpesa >= 0:
            break
        print("Amount cannot be negative.")

    confirmation = input(
        "\nSave these corrected figures? (yes/no): "
    ).strip().casefold()

    if confirmation != "yes":
        print("Correction cancelled. No changes were saved.")
        return

    # Preserve the first/original figures only once.
    if "original_values" not in selected_closing:
        selected_closing["original_values"] = {
            "actual_cash": selected_closing["actual_cash"],
            "actual_mpesa": selected_closing["actual_mpesa"],
            "cash_difference": selected_closing["cash_difference"],
            "mpesa_difference": selected_closing["mpesa_difference"],
            "total_actual": selected_closing["total_actual"],
            "total_difference": selected_closing["total_difference"]
        }

    if "corrections" not in selected_closing:
        selected_closing["corrections"] = []

    now = datetime.now()
    previous_values = {
        "actual_cash": selected_closing["actual_cash"],
        "actual_mpesa": selected_closing["actual_mpesa"],
        "total_actual": selected_closing["total_actual"],
        "total_difference": selected_closing["total_difference"]
    }

    # Update the active/current closing figures.
    selected_closing["actual_cash"] = corrected_cash
    selected_closing["cash_difference"] = (
        corrected_cash - selected_closing["expected_cash"]
    )
    selected_closing["actual_mpesa"] = corrected_mpesa
    selected_closing["mpesa_difference"] = (
        corrected_mpesa - selected_closing["expected_mpesa"]
    )
    selected_closing["total_actual"] = corrected_cash + corrected_mpesa
    selected_closing["total_difference"] = (
        selected_closing["total_actual"]
        - selected_closing["total_expected"]
    )

    correction_entry = {
        "correction_number": len(selected_closing["corrections"]) + 1,
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "reason": reason,
        "authorized_by": "Owner (PIN verified)",
        "previous_values": previous_values,
        "corrected_values": {
            "actual_cash": corrected_cash,
            "actual_mpesa": corrected_mpesa,
            "total_actual": selected_closing["total_actual"],
            "total_difference": selected_closing["total_difference"]
        }
    }

    selected_closing["corrections"].append(correction_entry)
    save_closings(closings)

    print("\n========== CORRECTION SAVED ==========")
    print(f"Closing ID: {closing_id}")
    print(f"Correction number: {correction_entry['correction_number']}")
    print(f"Corrected actual cash: KSh {corrected_cash:.2f}")
    print(f"Corrected actual M-Pesa: KSh {corrected_mpesa:.2f}")
    print(f"New actual total: KSh {selected_closing['total_actual']:.2f}")
    print(f"New difference: KSh {selected_closing['total_difference']:.2f}")
    print(f"Reason: {reason}")
    print(f"Recorded at: {correction_entry['date']} {correction_entry['time']}")
    print("Original figures and correction history have been preserved.")
    print("======================================")


# VIEW CLOSING CORRECTION AUDIT HISTORY
def view_correction_history():
    closings = load_closings()
    found_corrections = False

    print("\n========== CLOSING CORRECTION AUDIT ==========")

    for closing in sorted(
        closings, key=lambda item: item["closing_id"], reverse=True
    ):
        corrections = closing.get("corrections", [])
        if not corrections:
            continue

        found_corrections = True
        print(f"\nClosing ID: {closing['closing_id']} | Date: {closing['date']}")

        original = closing.get("original_values")
        if original:
            print("Original figures (before the first correction):")
            print(f"  Actual cash: KSh {original['actual_cash']:.2f}")
            print(f"  Actual M-Pesa: KSh {original['actual_mpesa']:.2f}")
            print(f"  Actual total: KSh {original['total_actual']:.2f}")
            print(f"  Difference: KSh {original['total_difference']:.2f}")

        for entry in corrections:
            print("\n----------------------------------------------")
            print(f"Correction #{entry['correction_number']}")
            print(f"When: {entry['date']} {entry['time']}")
            print(f"Authorized by: {entry['authorized_by']}")
            print(f"Reason: {entry['reason']}")
            print("Previous figures:")
            print(
                f"  Cash: KSh "
                f"{entry['previous_values']['actual_cash']:.2f}"
            )
            print(
                f"  M-Pesa: KSh "
                f"{entry['previous_values']['actual_mpesa']:.2f}"
            )
            print("Corrected figures:")
            print(
                f"  Cash: KSh "
                f"{entry['corrected_values']['actual_cash']:.2f}"
            )
            print(
                f"  M-Pesa: KSh "
                f"{entry['corrected_values']['actual_mpesa']:.2f}"
            )
            print(
                f"  Total: KSh "
                f"{entry['corrected_values']['total_actual']:.2f}"
            )
            print(
                f"  Difference: KSh "
                f"{entry['corrected_values']['total_difference']:.2f}"
            )

    if not found_corrections:
        print("No closing corrections have been recorded yet.")

    print("==============================================")

# PAYMENT METHOD
def get_payment_method():
    while True:
        print("\nPAYMENT METHOD")
        print("1. Cash")
        print("2. M-Pesa")

        choice = input("Choose payment method: ").strip()

        if choice == "1":
            return "Cash"
        elif choice == "2":
            return "M-Pesa"
        else:
            print("ERROR: Choose 1 for Cash or 2 for M-Pesa.")


# RECORD SALE
def record_sale(
    product_name,
    sale_type,
    quantity,
    description,
    revenue,
    cost,
    payment_method
):
    sales = load_sales()

    sale_id = 1

    if sales:
        sale_id = max(sale["sale_id"] for sale in sales) + 1

    now = datetime.now()

    sale = {
        "sale_id": sale_id,
        "product": product_name,
        "sale_type": sale_type,
        "quantity": quantity,
        "description": description,
        "revenue": revenue,
        "cost": round(cost, 2),
        "profit": round(revenue - cost, 2),
        "payment_method": payment_method,
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S")
    }

    sales.append(sale)
    save_sales(sales)

    return sale


# INTEGER INPUT
def get_integer(prompt):
    while True:
        try:
            number = int(input(prompt))
            return number
        except ValueError:
            print("ERROR: Please enter a whole number!")


# FIND PRODUCT
def find_product_name(stock, name):
    for product in stock:
        if product.casefold() == name.casefold():
            return product

    return None


# CONFIGURE PRODUCT PORTIONS
def configure_portions(product):
    portions = product["portions"]

    print("\n---------- PORTION SETUP ----------")

    while True:
        portion_name = input(
            "Enter portion name (or type done): "
        ).strip()

        if portion_name.casefold() == "done":
            break

        if portion_name == "":
            print("ERROR: Portion name cannot be empty!")
            continue

        portion_ml = get_integer("Enter portion size (ml): ")
        portion_price = get_integer("Enter portion selling price (KSh): ")

        if portion_ml <= 0:
            print("ERROR: Portion size must be greater than zero!")

        elif portion_ml > product["bottle_size"]:
            print("ERROR: Portion cannot exceed bottle size!")

        elif portion_price <= 0:
            print("ERROR: Portion price must be greater than zero!")

        else:
            portions[portion_name] = {
                "ml": portion_ml,
                "price": portion_price
            }

            print(f"{portion_name} saved successfully!")

    print("\nCONFIGURED PORTIONS")

    for name, details in portions.items():
        print(
            f"{name}: {details['ml']}ml - "
            f"KSh {details['price']}"
        )


# LOAD INVENTORY
stock = load_stock()


# PREPARE PRODUCTS FOR POURING
stock_updated = False

for product, details in stock.items():
    if "allow_pours" not in details:
        details["allow_pours"] = False
        stock_updated = True

    if "portions" not in details:
        details["portions"] = {}
        stock_updated = True

    if "opened_bottles" not in details:
        details["opened_bottles"] = []
        stock_updated = True

if stock_updated:
    save_stock(stock)


# OPTION 21: DAILY AUTOMATIC BACKUP PROTECTION
run_daily_automatic_backup()


# SPIRITLEDGER MENU
print("==============================")
print("       SPIRITLEDGER")
print("   STOCK & SALES MANAGEMENT")
print("==============================")


while True:

    print("\n---------- MENU ----------")
    print("1. View all stock")
    print("2. Sell a product")
    print("3. Add new product")
    print("4. Restock a product")
    print("5. Exit")
    print("6. Open a sealed bottle")
    print("7. View opened bottles")
    print("8. Sell a portion")
    print("9. View sales history")
    print("10. Payment & financial summary")
    print("11. Daily sales report")
    print("12. Daily closing & reconciliation")
    print("13. View closing history")
    print("15. Owner PIN & closing corrections")
    print("16. View closing correction audit")
    print("17. Create data backup")
    print("18. View backup history")
    print("19. Restore a backup")
    print("20. Run data integrity check")
    print("--------------------------")

    choice = input("Choose an option: ").strip()

    # OPTION 1: VIEW STOCK
    if choice == "1":

        print("\nCURRENT STOCK")
        print("--------------------------")

        for product, details in stock.items():
            print(f"Product: {product}")
            print(f"Bottle size: {details['bottle_size']} ml")
            print(f"Purchase price: KSh {details['purchase_price']}")
            print(f"Selling price: KSh {details['selling_price']}")
            print(f"Sealed bottles: {details['sealed_stock']}")
            print(f"Pouring enabled: {details['allow_pours']}")
            print("--------------------------")

    # OPTION 2: SELL SEALED BOTTLES
    elif choice == "2":

        product_name = input("Enter product name: ").strip()
        matched_product = find_product_name(stock, product_name)

        if matched_product is None:
            print("ERROR: Product not found!")

        else:
            product = stock[matched_product]
            sold = get_integer("How many bottles were sold? ")
            available = product["sealed_stock"]

            if sold <= 0:
                print("ERROR: Sale quantity must be greater than zero!")

            elif sold > available:
                print("ERROR: Not enough stock!")

            else:
                purchase_price = product["purchase_price"]
                selling_price = product["selling_price"]

                payment_method = get_payment_method()

                total_revenue = selling_price * sold
                total_cost = purchase_price * sold

                sale = record_sale(
                    product_name=matched_product,
                    sale_type="sealed",
                    quantity=sold,
                    description=f"{sold} sealed bottle(s)",
                    revenue=total_revenue,
                    cost=total_cost,
                    payment_method=payment_method
                )

                product["sealed_stock"] -= sold
                save_stock(stock)

                print("--------------------------")
                print("SALE SUCCESSFUL!")
                print(f"Sale ID: {sale['sale_id']}")
                print(f"Product: {matched_product}")
                print(f"Bottles sold: {sold}")
                print(f"Payment: {payment_method}")
                print(f"Remaining stock: {product['sealed_stock']}")
                print(f"Sale revenue: KSh {sale['revenue']}")
                print(f"Cost: KSh {sale['cost']:.2f}")
                print(f"Profit: KSh {sale['profit']:.2f}")
                print("--------------------------")

    # OPTION 3: ADD NEW PRODUCT
    elif choice == "3":

        new_product = input("Enter new product name: ").strip()

        if new_product == "":
            print("ERROR: Product name cannot be empty!")

        elif find_product_name(stock, new_product) is not None:
            print("ERROR: Product already exists!")

        else:
            bottle_size = get_integer("Enter bottle size (ml): ")
            purchase_price = get_integer("Enter purchase price (KSh): ")
            selling_price = get_integer("Enter sealed selling price (KSh): ")
            quantity = get_integer("Enter opening sealed stock: ")

            allow_pours = input(
                "Will this product also be sold in portions? (yes/no): "
            ).strip().casefold()

            if bottle_size <= 0:
                print("ERROR: Bottle size must be greater than zero!")

            elif purchase_price < 0:
                print("ERROR: Purchase price cannot be negative!")

            elif selling_price <= purchase_price:
                print("ERROR: Selling price must be greater than purchase price!")

            elif quantity < 0:
                print("ERROR: Stock cannot be negative!")

            elif allow_pours not in ["yes", "no"]:
                print("ERROR: Please enter yes or no!")

            else:
                stock[new_product] = {
                    "bottle_size": bottle_size,
                    "purchase_price": purchase_price,
                    "selling_price": selling_price,
                    "sealed_stock": quantity,
                    "allow_pours": allow_pours == "yes",
                    "portions": {},
                    "opened_bottles": []
                }

                if allow_pours == "yes":
                    configure_portions(stock[new_product])

                save_stock(stock)

                print("--------------------------")
                print("PRODUCT ADDED SUCCESSFULLY!")
                print(f"Product: {new_product}")
                print(f"Bottle size: {bottle_size} ml")
                print(f"Purchase price: KSh {purchase_price}")
                print(f"Sealed selling price: KSh {selling_price}")
                print(f"Sealed stock: {quantity}")
                print(f"Pouring enabled: {allow_pours == 'yes'}")
                print("--------------------------")

    # OPTION 4: RESTOCK PRODUCT
    elif choice == "4":

        product_name = input("Enter product name to restock: ").strip()
        matched_product = find_product_name(stock, product_name)

        if matched_product is None:
            print("ERROR: Product not found!")

        else:
            quantity = get_integer("How many bottles were received? ")

            if quantity <= 0:
                print("ERROR: Restock quantity must be greater than zero!")

            else:
                stock[matched_product]["sealed_stock"] += quantity
                save_stock(stock)

                print("--------------------------")
                print("RESTOCK SUCCESSFUL!")
                print(f"Product: {matched_product}")
                print(f"Bottles received: {quantity}")
                print(
                    f"New sealed stock: "
                    f"{stock[matched_product]['sealed_stock']}"
                )
                print("--------------------------")

    # OPTION 5: EXIT
    elif choice == "5":

        print("Closing SpiritLedger. Goodbye!")
        break

    # OPTION 6: OPEN A SEALED BOTTLE
    elif choice == "6":

        product_name = input("Enter product name to open: ").strip()
        matched_product = find_product_name(stock, product_name)

        if matched_product is None:
            print("ERROR: Product not found!")

        else:
            product = stock[matched_product]

            if not product["allow_pours"]:
                print("ERROR: Pouring is not enabled for this product!")

            elif product["sealed_stock"] <= 0:
                print("ERROR: No sealed bottles available!")

            else:
                print("--------------------------")
                print(f"Product: {matched_product}")
                print(f"Bottle size: {product['bottle_size']} ml")
                print(f"Sealed bottles available: {product['sealed_stock']}")
                print("--------------------------")

                confirmation = input(
                    "Confirm opening one bottle? (yes/no): "
                ).strip().casefold()

                if confirmation == "yes":

                    opened_bottles = product["opened_bottles"]

                    bottle_id = max(
                        (
                            bottle["bottle_id"]
                            for bottle in opened_bottles
                        ),
                        default=0
                    ) + 1

                    product["sealed_stock"] -= 1

                    opened_bottles.append({
                        "bottle_id": bottle_id,
                        "remaining_ml": product["bottle_size"]
                    })

                    save_stock(stock)

                    print("--------------------------")
                    print("BOTTLE OPENED SUCCESSFULLY!")
                    print(f"Product: {matched_product}")
                    print(f"Opened bottle: #{bottle_id}")
                    print(f"Liquid remaining: {product['bottle_size']} ml")
                    print(f"Sealed stock remaining: {product['sealed_stock']}")
                    print("--------------------------")

                elif confirmation == "no":
                    print("Opening cancelled. Stock unchanged.")

                else:
                    print("ERROR: Please enter yes or no!")

    # OPTION 7: VIEW OPENED BOTTLES
    elif choice == "7":

        print("\n========== OPENED BOTTLES ==========")

        found_opened_bottles = False

        for product_name, product in stock.items():

            if product["opened_bottles"]:
                found_opened_bottles = True

                print(f"\nProduct: {product_name}")

                total_remaining = 0

                for bottle in product["opened_bottles"]:
                    remaining = bottle["remaining_ml"]
                    total_remaining += remaining

                    print(f"Bottle #{bottle['bottle_id']}")
                    print(
                        f"Remaining: {remaining} ml / "
                        f"{product['bottle_size']} ml"
                    )

                print(f"Total opened bottles: {len(product['opened_bottles'])}")
                print(f"Total liquid remaining: {total_remaining} ml")
                print("-----------------------------------")

        if not found_opened_bottles:
            print("No opened bottles found.")

        print("===================================")

    # OPTION 8: SELL A PORTION
    elif choice == "8":

        product_name = input("Enter product name: ").strip()
        matched_product = find_product_name(stock, product_name)

        if matched_product is None:
            print("ERROR: Product not found!")

        else:
            product = stock[matched_product]

            if not product["allow_pours"]:
                print("ERROR: Pouring is not enabled for this product!")

            elif not product["portions"]:
                print("ERROR: No portions configured for this product!")

            else:
                print("\nAVAILABLE PORTIONS")

                for name, details in product["portions"].items():
                    print(
                        f"{name}: {details['ml']}ml - "
                        f"KSh {details['price']}"
                    )

                portion_name = input(
                    "\nEnter portion name: "
                ).strip()

                matched_portion = None

                for name in product["portions"]:
                    if name.casefold() == portion_name.casefold():
                        matched_portion = name
                        break

                if matched_portion is None:
                    print("ERROR: Portion not found!")

                else:
                    portion = product["portions"][matched_portion]

                    portion_ml = portion["ml"]
                    portion_price = portion["price"]

                    # Find oldest opened bottle with enough liquid
                    selected_bottle = None

                    for bottle in product["opened_bottles"]:
                        if bottle["remaining_ml"] >= portion_ml:
                            selected_bottle = bottle
                            break

                    if selected_bottle is None:
                        print(
                            "ERROR: No opened bottle has enough liquid."
                        )
                        print(
                            "Please open another bottle using Option 6."
                        )

                    else:
                        payment_method = get_payment_method()

                        liquid_cost = (
                            product["purchase_price"]
                            / product["bottle_size"]
                        ) * portion_ml

                        # Record transaction before deducting stock
                        sale = record_sale(
                            product_name=matched_product,
                            sale_type="portion",
                            quantity=1,
                            description=f"{matched_portion} ({portion_ml}ml)",
                            revenue=portion_price,
                            cost=liquid_cost,
                            payment_method=payment_method
                        )

                        selected_bottle["remaining_ml"] -= portion_ml

                        save_stock(stock)

                        print("--------------------------")
                        print("POURING SALE SUCCESSFUL!")
                        print(f"Sale ID: {sale['sale_id']}")
                        print(f"Product: {matched_product}")
                        print(f"Portion: {matched_portion}")
                        print(f"Quantity poured: {portion_ml} ml")
                        print(f"Payment: {payment_method}")
                        print(
                            f"Opened bottle: "
                            f"#{selected_bottle['bottle_id']}"
                        )
                        print(
                            f"Liquid remaining: "
                            f"{selected_bottle['remaining_ml']} ml"
                        )
                        print(f"Sale revenue: KSh {sale['revenue']}")
                        print(f"Cost: KSh {sale['cost']:.2f}")
                        print(
                            f"Estimated gross profit: "
                            f"KSh {sale['profit']:.2f}"
                        )
                        print("--------------------------")

    
    # OPTION 9: VIEW SALES HISTORY
    elif choice == "9":

        sales = load_sales()

        print("\n========== SALES HISTORY ==========")

        if not sales:

            print("No sales recorded yet.")

        else:

            total_revenue = 0
            total_cost = 0
            total_profit = 0

            for sale in sales:

                print("\n-----------------------------------")
                print(f"Sale ID: {sale['sale_id']}")
                print(f"Date: {sale['date']}")
                print(f"Time: {sale['time']}")
                print(f"Product: {sale['product']}")
                print(f"Sale type: {sale['sale_type']}")
                print(f"Description: {sale['description']}")
                print(f"Quantity: {sale['quantity']}")
                print(f"Payment: {sale['payment_method']}")
                print(f"Revenue: KSh {sale['revenue']:.2f}")
                print(f"Cost: KSh {sale['cost']:.2f}")
                print(f"Profit: KSh {sale['profit']:.2f}")

                total_revenue += sale["revenue"]
                total_cost += sale["cost"]
                total_profit += sale["profit"]

            print("\n========== SALES SUMMARY ==========")
            print(f"Total transactions: {len(sales)}")
            print(f"Total revenue: KSh {total_revenue:.2f}")
            print(f"Total cost: KSh {total_cost:.2f}")
            print(f"Total profit: KSh {total_profit:.2f}")
            print("===================================")
    # OPTION 10: PAYMENT & FINANCIAL SUMMARY
    elif choice == "10":

        sales = load_sales()

        cash_total = 0
        mpesa_total = 0
        total_revenue = 0
        total_cost = 0
        total_profit = 0

        for sale in sales:

            revenue = sale["revenue"]

            total_revenue += revenue
            total_cost += sale["cost"]
            total_profit += sale["profit"]

            if sale["payment_method"] == "Cash":
                cash_total += revenue

            elif sale["payment_method"] == "M-Pesa":
                mpesa_total += revenue

        print("\n====== PAYMENT & FINANCIAL SUMMARY ======")
        print(f"Cash received: KSh {cash_total:.2f}")
        print(f"M-Pesa received: KSh {mpesa_total:.2f}")
        print("-----------------------------------------")
        print(f"Total revenue: KSh {total_revenue:.2f}")
        print(f"Total cost: KSh {total_cost:.2f}")
        print(f"Gross profit: KSh {total_profit:.2f}")
        print(f"Total transactions: {len(sales)}")
        print("=========================================")

    
    # OPTION 11: DAILY SALES REPORT
    elif choice == "11":

        sales = load_sales()

        today = datetime.now().strftime("%Y-%m-%d")

        cash_total = 0
        mpesa_total = 0
        total_revenue = 0
        total_cost = 0
        total_profit = 0
        transactions = 0

        for sale in sales:

            if sale["date"] == today:

                transactions += 1

                revenue = sale["revenue"]

                total_revenue += revenue
                total_cost += sale["cost"]
                total_profit += sale["profit"]

                if sale["payment_method"] == "Cash":
                    cash_total += revenue

                elif sale["payment_method"] == "M-Pesa":
                    mpesa_total += revenue

        print("\n========== DAILY SALES REPORT ==========")
        print(f"Report date: {today}")
        print("----------------------------------------")
        print(f"Cash received: KSh {cash_total:.2f}")
        print(f"M-Pesa received: KSh {mpesa_total:.2f}")
        print("----------------------------------------")
        print(f"Total revenue: KSh {total_revenue:.2f}")
        print(f"Total cost: KSh {total_cost:.2f}")
        print(f"Gross profit: KSh {total_profit:.2f}")
        print("----------------------------------------")
        print(f"Transactions today: {transactions}")
        print("========================================")
    
    # OPTION 12: DAILY CLOSING & RECONCILIATION
    elif choice == "12":

        sales = load_sales()
        closings = load_closings()

        today = datetime.now().strftime("%Y-%m-%d")
        current_time = datetime.now().strftime("%H:%M:%S")

        # OPTION 14: PREVENT DUPLICATE DAILY CLOSINGS
        existing_closing = None

        for closing in closings:
            if closing["date"] == today:
                existing_closing = closing
                break

        if existing_closing:
            print("\\n========== CLOSING ALREADY COMPLETED ==========")
            print("A closing record already exists for today.")
            print(f"Closing ID: {existing_closing['closing_id']}")
            print(f"Date: {existing_closing['date']}")
            print(f"Time: {existing_closing['time']}")
            print("-----------------------------------------------")
            print(
                f"Expected total: KSh "
                f"{existing_closing['total_expected']:.2f}"
            )
            print(
                f"Actual total: KSh "
                f"{existing_closing['total_actual']:.2f}"
            )
            print(
                f"Difference: KSh "
                f"{existing_closing['total_difference']:.2f}"
            )
            print("-----------------------------------------------")
            print("No new closing has been created.")
            print("Contact the owner if a correction is needed.")
            print("===============================================")

        else:
            expected_cash = 0
            expected_mpesa = 0
            transactions = 0

            # CALCULATE EXPECTED PAYMENTS
            for sale in sales:
                if sale["date"] == today:
                    transactions += 1

                    if sale["payment_method"] == "Cash":
                        expected_cash += sale["revenue"]
                    elif sale["payment_method"] == "M-Pesa":
                        expected_mpesa += sale["revenue"]

            print("\\n========== DAILY CLOSING ==========")
            print(f"Date: {today}")
            print("-----------------------------------")
            print(f"Expected Cash: KSh {expected_cash:.2f}")
            print(f"Expected M-Pesa: KSh {expected_mpesa:.2f}")
            print("-----------------------------------")

            # ENTER ACTUAL CASH
            while True:
                actual_cash = get_integer("Enter actual cash counted: KSh ")
                if actual_cash >= 0:
                    break
                print("Amount cannot be negative.")

            # ENTER ACTUAL M-PESA
            while True:
                actual_mpesa = get_integer(
                    "Enter actual M-Pesa received: KSh "
                )
                if actual_mpesa >= 0:
                    break
                print("Amount cannot be negative.")

            # CALCULATE DIFFERENCES
            cash_difference = actual_cash - expected_cash
            mpesa_difference = actual_mpesa - expected_mpesa
            total_expected = expected_cash + expected_mpesa
            total_actual = actual_cash + actual_mpesa
            total_difference = total_actual - total_expected

            # CREATE CLOSING RECORD
            closing_id = 1 if not closings else max(
                closing["closing_id"] for closing in closings
            ) + 1

            closing_record = {
                "closing_id": closing_id,
                "date": today,
                "time": current_time,
                "transactions": transactions,
                "expected_cash": expected_cash,
                "actual_cash": actual_cash,
                "cash_difference": cash_difference,
                "expected_mpesa": expected_mpesa,
                "actual_mpesa": actual_mpesa,
                "mpesa_difference": mpesa_difference,
                "total_expected": total_expected,
                "total_actual": total_actual,
                "total_difference": total_difference
            }

            closings.append(closing_record)
            save_closings(closings)

            # DISPLAY CLOSING REPORT
            print("\\n========== CLOSING REPORT ==========")
            print(f"Closing ID: {closing_id}")
            print(f"Date: {today}")
            print(f"Transactions: {transactions}")
            print("-----------------------------------")
            print(f"Expected Cash: KSh {expected_cash:.2f}")
            print(f"Actual Cash: KSh {actual_cash:.2f}")

            if cash_difference < 0:
                print(f"Cash SHORTAGE: KSh {abs(cash_difference):.2f}")
            elif cash_difference > 0:
                print(f"Cash EXCESS: KSh {cash_difference:.2f}")
            else:
                print("Cash: BALANCED")

            print("-----------------------------------")
            print(f"Expected M-Pesa: KSh {expected_mpesa:.2f}")
            print(f"Actual M-Pesa: KSh {actual_mpesa:.2f}")

            if mpesa_difference < 0:
                print(f"M-Pesa SHORTAGE: KSh {abs(mpesa_difference):.2f}")
            elif mpesa_difference > 0:
                print(f"M-Pesa EXCESS: KSh {mpesa_difference:.2f}")
            else:
                print("M-Pesa: BALANCED")

            print("-----------------------------------")
            print(f"Expected Total: KSh {total_expected:.2f}")
            print(f"Actual Total: KSh {total_actual:.2f}")

            if total_difference < 0:
                print(f"TOTAL SHORTAGE: KSh {abs(total_difference):.2f}")
            elif total_difference > 0:
                print(f"TOTAL EXCESS: KSh {total_difference:.2f}")
            else:
                print("TOTAL: BALANCED")

            print("===================================")
            print("Daily closing saved successfully.")
            print("You may close the day even with discrepancies.")

    # OPTION 13: VIEW CLOSING HISTORY
    elif choice == "13":

        closings = load_closings()
        print("\n========== CLOSING HISTORY ==========")

        if not closings:
            print("No closing records found.")
        else:
            for closing in sorted(
                closings,
                key=lambda item: item["closing_id"],
                reverse=True
            ):
                print("\n-----------------------------------")
                print(f"Closing ID: {closing['closing_id']}")
                print(f"Date: {closing['date']}")
                print(f"Time: {closing['time']}")
                print(f"Expected total: KSh {closing['total_expected']:.2f}")
                print(f"Current actual total: KSh {closing['total_actual']:.2f}")
                print(f"Current difference: KSh {closing['total_difference']:.2f}")
                print(
                    f"Corrections recorded: "
                    f"{len(closing.get('corrections', []))}"
                )

        print("====================================")

    # OPTION 15: OWNER-ONLY CLOSING CORRECTIONS
    elif choice == "15":

        if verify_owner_pin():
            print("Owner access granted.")
            correct_closing()
        else:
            print("Owner access denied.")

    # OPTION 16: VIEW CORRECTION AUDIT HISTORY
    elif choice == "16":

        if verify_owner_pin():
            view_correction_history()
        else:
            print("Owner access denied.")

        # OPTION 17: CREATE DATA BACKUP
    elif choice == "17":

        if verify_owner_pin():
            create_backup()

    # OPTION 18: VIEW BACKUP HISTORY
    elif choice == "18":

        if verify_owner_pin():
            view_backup_history()

    # OPTION 19: RESTORE A BACKUP
    elif choice == "19":

        if verify_owner_pin():
            restore_backup()

    # OPTION 20: READ-ONLY DATA INTEGRITY CHECK
    elif choice == "20":

        if verify_owner_pin():
            run_data_integrity_check()

    # INVALID MENU OPTION
    else:
        print("ERROR: Invalid choice. Please select a valid menu option.")
