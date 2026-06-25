#!/usr/bin/env python3
"""
Batch File Renamer
A robust, user-friendly utility to rename files using custom patterns.
Supports find & replace, regex, casing changes, sequential numbering, and date tokens.
Includes safety preview and transaction-like rollback.
"""

import os
import sys
import re
import datetime
import argparse
import fnmatch
import pathlib
import uuid

# Terminal Colors
COLOR_GREEN = "\033[92m"
COLOR_RED = "\033[91m"
COLOR_YELLOW = "\033[93m"
COLOR_BLUE = "\033[94m"
COLOR_CYAN = "\033[96m"
COLOR_BOLD = "\033[1m"
COLOR_RESET = "\033[0m"

# Auto-detect TTY color support
USE_COLOR = sys.stdout.isatty()

def color_text(text, color):
    """Wraps text in terminal color codes if supported."""
    if USE_COLOR:
        return f"{color}{text}{COLOR_RESET}"
    return text

def truncate_string(s, max_len):
    """Truncates string to fit max_len, appending ellipses if needed."""
    if len(s) <= max_len:
        return s
    return s[:max_len-3] + "..."

def to_snake_case(s):
    """Converts a string to snake_case."""
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', s)
    s = re.sub(r'[^a-zA-Z0-9]+', '_', s)
    return s.lower().strip('_')

def to_kebab_case(s):
    """Converts a string to kebab-case."""
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1-\2', s)
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s)
    return s.lower().strip('-')

def to_camel_case(s):
    """Converts a string to camelCase."""
    s = re.sub(r'([a-z0-9])([A-Z])', r'\1 \2', s)
    words = re.split(r'[^a-zA-Z0-9]+', s)
    words = [w.capitalize() for w in words if w]
    if not words:
        return ""
    return words[0].lower() + "".join(words[1:])

def generate_new_name(file_path, index, total_files, pattern, find_str=None, replace_str=None, use_regex=False, case_mode=None):
    """Generates the new filename for a given file based on renaming rules."""
    stat = file_path.stat()
    mtime = stat.st_mtime
    ctime = getattr(stat, 'st_birthtime', stat.st_ctime)
    
    base_name = file_path.stem
    ext_no_dot = file_path.suffix.lstrip('.')
    
    # 1. Apply find and replace to the original base name first (if find string is provided)
    modified_base = base_name
    if find_str is not None:
        if use_regex:
            try:
                modified_base = re.sub(find_str, replace_str or "", modified_base)
            except re.error as e:
                raise ValueError(f"Invalid Regex pattern '{find_str}': {e}")
        else:
            modified_base = modified_base.replace(find_str, replace_str or "")
            
    # 2. Resolve the pattern if provided, otherwise default pattern is [name]
    actual_pattern = pattern if pattern else "[name]"
    new_base = actual_pattern
    
    # Parse tokens in pattern
    tokens = re.findall(r'\[([^\]]+)\]', actual_pattern)
    auto_width = len(str(total_files))
    
    for token in tokens:
        full_token = f"[{token}]"
        token_lower = token.lower()
        
        if token_lower == "name":
            new_base = new_base.replace(full_token, modified_base)
        elif token_lower == "ext":
            new_base = new_base.replace(full_token, ext_no_dot)
        elif token_lower.startswith("num"):
            # Format: [num:width:start:step]
            parts = token.split(':')
            width = auto_width
            start = 1
            step = 1
            
            if len(parts) > 1 and parts[1]:
                try:
                    width = int(parts[1])
                except ValueError:
                    raise ValueError(f"Invalid padding width in token: {full_token}")
            if len(parts) > 2 and parts[2]:
                try:
                    start = int(parts[2])
                except ValueError:
                    raise ValueError(f"Invalid starting index in token: {full_token}")
            if len(parts) > 3 and parts[3]:
                try:
                    step = int(parts[3])
                except ValueError:
                    raise ValueError(f"Invalid step value in token: {full_token}")
            
            val = start + index * step
            formatted_num = f"{val:0{width}d}" if width > 0 else str(val)
            new_base = new_base.replace(full_token, formatted_num)
            
        elif token_lower.startswith("date"):
            parts = token.split(':', 1)
            fmt = "%Y-%m-%d"
            if len(parts) > 1 and parts[1]:
                fmt = parts[1]
            try:
                formatted_date = datetime.datetime.fromtimestamp(mtime).strftime(fmt)
            except Exception as e:
                raise ValueError(f"Invalid date format in token '{full_token}': {e}")
            new_base = new_base.replace(full_token, formatted_date)
            
        elif token_lower.startswith("cdate"):
            parts = token.split(':', 1)
            fmt = "%Y-%m-%d"
            if len(parts) > 1 and parts[1]:
                fmt = parts[1]
            try:
                formatted_date = datetime.datetime.fromtimestamp(ctime).strftime(fmt)
            except Exception as e:
                raise ValueError(f"Invalid creation date format in token '{full_token}': {e}")
            new_base = new_base.replace(full_token, formatted_date)
            
        elif token_lower.startswith("uuid"):
            parts = token.split(':')
            fmt = "standard"
            if len(parts) > 1 and parts[1]:
                fmt = parts[1].lower()
            
            while full_token in new_base:
                val = uuid.uuid4().hex if fmt == "hex" else str(uuid.uuid4())
                new_base = new_base.replace(full_token, val, 1)
            
    # 3. Apply case conversion if requested
    if case_mode:
        if case_mode == "lower":
            new_base = new_base.lower()
        elif case_mode == "upper":
            new_base = new_base.upper()
        elif case_mode == "title":
            new_base = new_base.title()
        elif case_mode == "swap":
            new_base = new_base.swapcase()
        elif case_mode == "snake":
            new_base = to_snake_case(new_base)
        elif case_mode == "kebab":
            new_base = to_kebab_case(new_base)
        elif case_mode == "camel":
            new_base = to_camel_case(new_base)
            
    # 4. Construct final filename
    has_ext_token = any(t.lower() == "ext" for t in tokens)
    if has_ext_token:
        new_name = new_base
    else:
        new_name = new_base + file_path.suffix
        
    if not new_name.strip():
        raise ValueError(f"Generated filename for '{file_path.name}' is empty.")
        
    return new_name

def apply_renaming(preview_rows):
    """Executes the renaming process with sequential tracking and rollback capability."""
    total = len(preview_rows)
    changed_rows = [row for row in preview_rows if row[2] != "No Change"]
    if not changed_rows:
        print(color_text("\nNo changes to apply.", COLOR_GREEN + COLOR_BOLD))
        return
        
    print(color_text(f"\nApplying renaming to {len(changed_rows)} files...", COLOR_BOLD + COLOR_CYAN))
    
    # Phase 1: Rename files to a temporary unique name to prevent cyclic overwrites
    temp_mappings = []
    run_id = uuid.uuid4().hex[:8]
    
    phase = 1
    try:
        for idx, (original_path, new_name, status, status_color) in enumerate(preview_rows):
            if status == "No Change":
                temp_mappings.append({
                    "original": original_path,
                    "temp": original_path,
                    "final": original_path,
                    "state": "final"
                })
                continue
                
            temp_name = f".tmp_rename_{run_id}_{idx}"
            temp_path = original_path.parent / temp_name
            
            # Intermediate rename
            original_path.rename(temp_path)
            temp_mappings.append({
                "original": original_path,
                "temp": temp_path,
                "final": original_path.parent / new_name,
                "state": "temp"
            })
            
        # Phase 2: Rename from temporary names to final names
        phase = 2
        for item in temp_mappings:
            if item["state"] == "temp":
                item["temp"].rename(item["final"])
                item["state"] = "final"
                
        print(color_text(f"Successfully renamed {len(changed_rows)} files!", COLOR_GREEN + COLOR_BOLD))
        
    except Exception as e:
        print(color_text(f"\nError occurred during renaming (Phase {phase}): {e}", COLOR_RED + COLOR_BOLD))
        print("Attempting to restore files to their original state (rollback)...")
        
        # Rollback logic
        for item in temp_mappings:
            if item["state"] == "temp":
                try:
                    if item["temp"].exists():
                        item["temp"].rename(item["original"])
                except Exception as rollback_err:
                    print(color_text(f"Failed to restore {item['temp']} to {item['original']}: {rollback_err}", COLOR_RED))
            elif item["state"] == "final" and item["original"] != item["final"]:
                try:
                    if item["final"].exists():
                        item["final"].rename(item["original"])
                except Exception as rollback_err:
                    print(color_text(f"Failed to restore {item['final']} to {item['original']}: {rollback_err}", COLOR_RED))
                    
        print(color_text("Rollback completed successfully.", COLOR_YELLOW + COLOR_BOLD))
        sys.exit(1)

def preview_changes(files, pattern, find_str, replace_str, use_regex, case_mode, interactive=False, dry_run=False, yes_to_all=False):
    """Generates preview of file renames, highlights collisions, and gets user confirmation."""
    total_files = len(files)
    preview_rows = []
    has_conflicts = False
    used_destinations = set()
    
    # Get set of all files physically present in the directory
    parent_dir = files[0].parent
    existing_files_in_dir = {f.name for f in parent_dir.iterdir() if f.is_file()}
    # Set of files we plan to rename (so they are excluded from collision check if we replace them)
    renaming_file_names = {f.name for f in files}
    
    for i, file_path in enumerate(files):
        try:
            new_name = generate_new_name(
                file_path=file_path,
                index=i,
                total_files=total_files,
                pattern=pattern,
                find_str=find_str,
                replace_str=replace_str,
                use_regex=use_regex,
                case_mode=case_mode
            )
        except ValueError as e:
            print(color_text(f"\nError in pattern formulation: {e}", COLOR_RED + COLOR_BOLD))
            if interactive:
                input("\nPress Enter to return...")
                return
            sys.exit(1)
            
        status = "OK"
        status_color = COLOR_GREEN
        
        if new_name == file_path.name:
            status = "No Change"
            status_color = COLOR_YELLOW
        elif new_name in used_destinations:
            status = "Collision (Duplicate targets)"
            status_color = COLOR_RED
            has_conflicts = True
        elif new_name in existing_files_in_dir and new_name not in renaming_file_names:
            status = "Collision (Target file exists)"
            status_color = COLOR_RED
            has_conflicts = True
            
        used_destinations.add(new_name)
        preview_rows.append((file_path, new_name, status, status_color))
        
    # Print the dry-run/preview table
    print(color_text("\n--- Renaming Preview ---", COLOR_BOLD + COLOR_CYAN))
    
    max_old_len = max(len(f.name) for f in files)
    max_old_len = min(max(max_old_len, 10), 45) # Clamp width for aesthetic layout
    
    max_new_len = max(len(row[1]) for row in preview_rows)
    max_new_len = min(max(max_new_len, 10), 45)
    
    header_old = "Original Name".ljust(max_old_len)
    header_new = "Proposed Name".ljust(max_new_len)
    print(color_text(f"{header_old}  ➔  {header_new}  | Status", COLOR_BOLD))
    print(color_text("-" * (max_old_len + max_new_len + 15), COLOR_BOLD))
    
    for file_path, new_name, status, status_color in preview_rows:
        old_trunc = truncate_string(file_path.name, max_old_len).ljust(max_old_len)
        new_trunc = truncate_string(new_name, max_new_len).ljust(max_new_len)
        
        arrow = "➔"
        if status == "No Change":
            arrow_colored = color_text(arrow, COLOR_YELLOW)
        elif "Collision" in status:
            arrow_colored = color_text(arrow, COLOR_RED)
        else:
            arrow_colored = color_text(arrow, COLOR_GREEN)
            
        print(f"{old_trunc}  {arrow_colored}  {new_trunc}  | {color_text(status, status_color)}")
        
    print(color_text("-" * (max_old_len + max_new_len + 15), COLOR_BOLD))
    
    if has_conflicts:
        print(color_text("\nError: Naming collisions detected! Please adjust your pattern or filter.", COLOR_RED + COLOR_BOLD))
        if interactive:
            input("\nPress Enter to return...")
            return
        sys.exit(1)
        
    if dry_run:
        print(color_text("\nDry run mode enabled. No changes were applied.", COLOR_YELLOW + COLOR_BOLD))
        if interactive:
            input("\nPress Enter to return...")
        return
        
    # Confirm
    if yes_to_all:
        confirmed = True
    else:
        confirm_msg = "\nAre you sure you want to apply these changes? (y/N): "
        user_input = input(color_text(confirm_msg, COLOR_BOLD + COLOR_YELLOW)).strip().lower()
        confirmed = user_input == 'y'
        
    if confirmed:
        apply_renaming(preview_rows)
        if interactive:
            input("\nPress Enter to continue...")
    else:
        print(color_text("\nRenaming cancelled.", COLOR_YELLOW))
        if interactive:
            input("\nPress Enter to return...")

def run_interactive():
    """Runs the step-by-step interactive wizard."""
    while True:
        os.system('clear' if os.name == 'posix' else 'cls')
        print(color_text("=" * 45, COLOR_BOLD + COLOR_CYAN))
        print(color_text("     ⚡ Batch File Renamer Wizard ⚡     ", COLOR_BOLD + COLOR_CYAN))
        print(color_text("=" * 45, COLOR_BOLD + COLOR_CYAN))
        print("Safely rename hundreds of files in seconds.\n")
        
        # 1. Target Directory selection
        default_dir = os.getcwd()
        dir_input = input(f"Enter directory path (default: {default_dir}): ").strip()
        target_dir = dir_input if dir_input else default_dir
        path = pathlib.Path(target_dir)
        
        if not path.is_dir():
            print(color_text("\nError: Directory path does not exist.", COLOR_RED))
            input("\nPress Enter to try again...")
            continue
            
        # 2. Filtering
        print("\nChoose how to select files to rename:")
        print("  [1] All files (excluding hidden files)")
        print("  [2] Filter by file extension (e.g. png, txt)")
        print("  [3] Custom glob pattern (e.g. vacation_*.jpg)")
        print("  [q] Quit wizard")
        
        filter_choice = input("\nSelect choice: ").strip().lower()
        if filter_choice == 'q':
            print("Exiting.")
            sys.exit(0)
            
        file_pattern = "*"
        if filter_choice == '2':
            ext = input("Enter file extension (e.g., jpg): ").strip().lstrip('.')
            if ext:
                file_pattern = f"*.{ext}"
        elif filter_choice == '3':
            file_pattern = input("Enter glob pattern (e.g. *holiday*): ").strip() or "*"
            
        # Gather matching files
        all_items = sorted(list(path.iterdir()))
        files_to_rename = []
        for item in all_items:
            if item.is_file() and not item.name.startswith('.'):
                if fnmatch.fnmatch(item.name, file_pattern):
                    files_to_rename.append(item)
                    
        if not files_to_rename:
            print(color_text(f"\nNo files matched '{file_pattern}' in {path.resolve()}", COLOR_YELLOW))
            input("\nPress Enter to start over...")
            continue
            
        print(color_text(f"\n✓ Found {len(files_to_rename)} file(s) matching '{file_pattern}'", COLOR_GREEN))
        
        # 3. Choose renaming operation
        print("\nChoose a renaming strategy:")
        print("  [1] Custom Name Pattern (best for vacation photos, sorting, logs)")
        print("  [2] Substring Search and Replace")
        print("  [3] Regular Expression Find/Replace")
        print("  [4] Case Modification Only")
        print("  [5] Rename to Random UUIDs")
        print("  [b] Back / Start over")
        
        strategy = input("\nSelect choice: ").strip().lower()
        if strategy == 'b':
            continue
            
        find_str = None
        replace_str = None
        use_regex = False
        pattern = None
        case_mode = None
        
        if strategy == '1':
            print(color_text("\nSupported Dynamic Placeholders:", COLOR_BOLD + COLOR_BLUE))
            print("  [name]         Original base filename (without extension)")
            print("  [ext]          Original extension (without dot)")
            print("  [num]          Sequential numbering (padded dynamically)")
            print("  [num:3]        Sequential numbering with width 3 (e.g. 001)")
            print("  [num:3:10:2]   Numbering with width 3, start index 10, step size 2")
            print("  [date]         Modification date (YYYY-MM-DD)")
            print("  [date:format]  Custom timestamp format (e.g. %Y_%m_%d_%H%M%S)")
            print("  [cdate]        Creation date (or birthtime) of file")
            print("  [uuid]         Random UUID (e.g. f81d4fae-7dec-11d0-a765-00a0c91e6bf6)")
            print("  [uuid:hex]     Random UUID in hex format (no dashes)")
            
            pattern = input("\nEnter name pattern (e.g. Photo_[num:3]): ").strip()
            if not pattern:
                print(color_text("Pattern cannot be empty.", COLOR_RED))
                input("\nPress Enter to continue...")
                continue
                
        elif strategy == '2':
            find_str = input("Find substring: ")
            replace_str = input("Replace with: ")
            
        elif strategy == '3':
            find_str = input("Find regex pattern: ")
            replace_str = input("Replace with: ")
            use_regex = True
            
        elif strategy == '4':
            print("\nSelect case style:")
            print("  [1] lowercase")
            print("  [2] UPPERCASE")
            print("  [3] Title Case")
            print("  [4] snake_case")
            print("  [5] kebab-case")
            print("  [6] camelCase")
            print("  [7] sWAP cASE")
            c_choice = input("\nChoice: ").strip()
            case_map = {
                "1": "lower", "2": "upper", "3": "title", "4": "snake",
                "5": "kebab", "6": "camel", "7": "swap"
            }
            case_mode = case_map.get(c_choice)
            if not case_mode:
                print(color_text("Invalid case choice.", COLOR_RED))
                input("\nPress Enter to continue...")
                continue
                
        elif strategy == '5':
            print("\nSelect UUID format:")
            print("  [1] Standard UUID (with dashes, e.g. 4b9b9a67-5d21-4f1a-8c88-e21d234a9b6c)")
            print("  [2] Hex UUID (no dashes, e.g. 4b9b9a675d214f1a8c88e21d234a9b6c)")
            uuid_choice = input("\nChoice (default: 1): ").strip()
            if uuid_choice == '2':
                pattern = "[uuid:hex]"
            else:
                pattern = "[uuid]"
                
        else:
            continue
            
        # Optional case wrapping
        if strategy in ('1', '2', '3'):
            apply_case = input("\nWould you like to apply case conversion to the resulting names? (y/N): ").strip().lower()
            if apply_case == 'y':
                print("\nSelect case style:")
                print("  [1] lowercase, [2] UPPERCASE, [3] Title Case, [4] snake_case, [5] kebab-case, [6] camelCase")
                c_choice = input("Choice: ").strip()
                case_map = {
                    "1": "lower", "2": "upper", "3": "title", "4": "snake", "5": "kebab", "6": "camel"
                }
                case_mode = case_map.get(c_choice)
                
        # Dry-run or rename option
        dry_choice = input("\nWould you like to perform a Dry Run (preview only, no write)? (Y/n): ").strip().lower()
        dry_run = dry_choice != 'n'
        
        preview_changes(
            files=files_to_rename,
            pattern=pattern,
            find_str=find_str,
            replace_str=replace_str,
            use_regex=use_regex,
            case_mode=case_mode,
            interactive=True,
            dry_run=dry_run,
            yes_to_all=False
        )

def main():
    parser = argparse.ArgumentParser(
        description="Batch Rename Files instantly using custom patterns.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run the interactive wizard guide
  python3 rename.py
  
  # Dry-run search-and-replace in the current directory
  python3 rename.py --find "vacation" --replace "summer" --dry-run
  
  # Rename photo files using a custom pattern with sequential numbering
  python3 rename.py --dir ~/Pictures --filter "*.jpg" --pattern "vacation_[num:3]"
  
  # Convert all file names in a folder to lowercase and kebab-case
  python3 rename.py --dir ./docs --case kebab --yes
  
  # Regex find-and-replace to clean prefixes (e.g., "2026-06-18_doc.txt" -> "doc.txt")
  python3 rename.py --find r"^\\d{4}-\\d{2}-\\d{2}_" --replace "" --regex
  
  # Rename all files in a folder to random standard UUIDs
  python3 rename.py --dir ./my_files --uuid
"""
    )
    
    parser.add_argument("-d", "--dir", help="Directory containing files to rename (default: current directory)")
    parser.add_argument("-p", "--pattern", help="New filename pattern (e.g., 'vacation_[num:3]')")
    parser.add_argument("-f", "--find", help="Substring or regex pattern to search for in filenames")
    parser.add_argument("-r", "--replace", help="Replacement string for matches")
    parser.add_argument("--regex", action="store_true", help="Treat search pattern as a regular expression")
    parser.add_argument("-c", "--case", choices=["lower", "upper", "title", "snake", "kebab", "camel", "swap"],
                        help="Convert filenames to a specific casing style")
    parser.add_argument("--filter", default="*", help="Glob pattern to filter target files (e.g., '*.jpg')")
    parser.add_argument("--uuid", action="store_true", help="Rename files to random standard UUIDs (shorthand for --pattern '[uuid]')")
    parser.add_argument("--uuid-hex", action="store_true", help="Rename files to random hex UUIDs (shorthand for --pattern '[uuid:hex]')")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without renaming files")
    parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt and rename immediately")
    parser.add_argument("-i", "--interactive", action="store_true", help="Force interactive wizard mode")
    
    args = parser.parse_args()
    
    if args.uuid and args.uuid_hex:
        parser.error("Only one of --uuid or --uuid-hex can be specified")
    if args.uuid:
        if args.pattern:
            parser.error("argument --pattern is not allowed with --uuid")
        args.pattern = "[uuid]"
    elif args.uuid_hex:
        if args.pattern:
            parser.error("argument --pattern is not allowed with --uuid-hex")
        args.pattern = "[uuid:hex]"
        
    has_action = any([args.pattern, args.find is not None, args.case])
    if args.interactive or not has_action:
        try:
            run_interactive()
        except (KeyboardInterrupt, EOFError):
            print("\nOperation cancelled.")
            sys.exit(0)
        return
        
    # CLI Mode Execution
    target_dir = args.dir if args.dir else os.getcwd()
    path = pathlib.Path(target_dir)
    if not path.is_dir():
        print(color_text(f"Error: Directory '{target_dir}' does not exist.", COLOR_RED))
        sys.exit(1)
        
    # Filter files
    all_items = sorted(list(path.iterdir()))
    files_to_rename = []
    for item in all_items:
        if item.is_file() and not item.name.startswith('.'):
            if fnmatch.fnmatch(item.name, args.filter):
                files_to_rename.append(item)
                
    if not files_to_rename:
        print(color_text(f"No files matched filter '{args.filter}' in {path.resolve()}.", COLOR_YELLOW))
        sys.exit(0)
        
    preview_changes(
        files=files_to_rename,
        pattern=args.pattern,
        find_str=args.find,
        replace_str=args.replace,
        use_regex=args.regex,
        case_mode=args.case,
        interactive=False,
        dry_run=args.dry_run,
        yes_to_all=args.yes
    )

if __name__ == "__main__":
    main()
