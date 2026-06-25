# Batch File Renamer ⚡

A fast, robust, and zero-dependency terminal utility written in Python 3 to batch-rename hundreds of files (e.g., vacation photos, document archives, music files) in seconds. It features both a step-by-step interactive command-line wizard and a powerful command-line interface (CLI) for advanced scripting.

## Features

- **Safe by Default**: Runs in dry-run mode or shows a tabular comparison table (Original ➔ Proposed) and asks for your explicit confirmation before renaming any files.
- **Transactional Rollbacks**: If any rename operation fails mid-process (due to permissions, disk space, etc.), it automatically attempts to roll back all previously renamed files in the batch back to their original names.
- **Collision Checking**: Automatically scans for duplicate target names or name clashes with existing files to prevent data loss.
- **Dynamic Placeholders**: Customize filenames with sequential counters, file creation/modification dates, and original name attributes.
- **Regular Expressions**: Search and replace using standard Python RegEx.
- **Case Formatting**: Convert filenames easily between lowercase, UPPERCASE, Title Case, snake_case, kebab-case, and camelCase.
- **Zero Dependencies**: Requires only Python 3.x and relies entirely on standard libraries.

---

## How to Run

Navigate to the directory where the script is located:
```bash
cd /Users/garynewsome/Scripts/batch-renamer
```

### 1. Interactive Mode (Wizard)
If you run the script without any parameters, it launches a step-by-step guided setup:
```bash
python3 rename.py
```
Or force interactive mode with:
```bash
python3 rename.py -i
```

The wizard will guide you to:
1. Specify the directory of the target files.
2. Filter target files (e.g. by file extension or custom glob pattern).
3. Select the operation (e.g. pattern rename, search & replace, regex, casing).
4. Enter pattern settings, choose optional casing formats, and choose if you want a dry run.
5. Review the preview and confirm the changes.

---

### 2. Command Line Interface (CLI) Mode
Run the script with flags to execute renames instantly.

#### CLI Arguments
- `-d, --dir`: Target directory containing files to rename (defaults to current working directory).
- `-f, --find`: Text or regex pattern to search for in filenames.
- `-r, --replace`: Replacement string for matches.
- `-p, --pattern`: Custom naming pattern (supports placeholders below).
- `-c, --case`: Casing conversions (`lower`, `upper`, `title`, `snake`, `kebab`, `camel`, `swap`).
- `--filter`: Glob pattern to filter target files (e.g. `*.jpg`, default is `*`).
- `--regex`: Treat the `--find` pattern as a regular expression.
- `--uuid`: Rename files to random standard UUIDs (shorthand for `--pattern "[uuid]"`).
- `--uuid-hex`: Rename files to random hex UUIDs (shorthand for `--pattern "[uuid:hex]"`).
- `--dry-run`: View proposed changes in a table without writing to disk.
- `-y, --yes`: Skip confirmation prompt and rename immediately (perfect for cron/automation).
- `-i, --interactive`: Force interactive wizard mode.

---

## Dynamic Placeholders for Patterns

When using `--pattern` or Option 1 in the interactive wizard, you can use these custom tags:

| Tag | Description | Example (for `photo.jpg` dated `2026-06-18`) |
| :--- | :--- | :--- |
| `[name]` | Original base filename (excluding extension) | `photo` |
| `[ext]` | Original file extension (excluding dot) | `jpg` |
| `[num]` | Sequential numbering, auto-padded to match file count | `01`, `02` (if 15 files) |
| `[num:W]` | Sequential numbering with custom padding width `W` | `[num:3]` ➔ `001`, `002` |
| `[num:W:S]` | Start numbering from index `S` | `[num:3:10]` ➔ `010`, `011` |
| `[num:W:S:T]` | Start numbering from `S`, incrementing by step `T` | `[num:3:10:5]` ➔ `010`, `015`, `020` |
| `[date]` | Modification date (`YYYY-MM-DD`) | `2026-06-18` |
| `[date:FMT]` | Custom modification date format (python strftime) | `[date:%Y%m%d]` ➔ `20260618` |
| `[cdate]` | Creation date (`YYYY-MM-DD`) | `2026-06-18` |
| `[cdate:FMT]` | Custom creation date format (python strftime) | `[cdate:%d-%b-%y]` ➔ `18-Jun-26` |
| `[uuid]` | Random standard UUID (with dashes) | `f81d4fae-7dec-11d0-a765-00a0c91e6bf6` |
| `[uuid:hex]` | Random hex UUID (no dashes) | `f81d4fae7dec11d0a76500a0c91e6bf6` |

---

## CLI Examples

### Example 1: Rename Vacation Photos (Sequential Numbering)
Rename all `.jpg` files in the folder `~/Pictures/Vacation` to `Hawai_001.jpg`, `Hawai_002.jpg`, etc.
```bash
python3 rename.py --dir ~/Pictures/Vacation --filter "*.jpg" --pattern "Hawai_[num:3]"
```

### Example 2: Add File Creation Date Prefix
Prefix all PDF files with their creation date (e.g. `2026-06-18_Report.pdf`):
```bash
python3 rename.py --dir ~/Documents --filter "*.pdf" --pattern "[cdate]_[name]"
```

### Example 3: Text Find and Replace
Find and replace all occurrences of `draft` with `final` in the current directory:
```bash
python3 rename.py --find "draft" --replace "final"
```

### Example 4: Regular Expression Cleanup
Remove leading numbers and spaces (e.g. `01 - intro.mp3` ➔ `intro.mp3`) using Regex:
```bash
python3 rename.py --filter "*.mp3" --find r"^\d+\s*-\s*" --replace "" --regex
```

### Example 5: Clean Up Casing
Convert all document filenames to clean `kebab-case` (e.g. `My Messy File Name.txt` ➔ `my-messy-file-name.txt`) with a dry-run first:
```bash
python3 rename.py --dir ./reports --case kebab --dry-run
```
*(If satisfied, remove `--dry-run` and add `--yes` to run instantly)*

### Example 6: Rename all Files to Random UUIDs
Rename all files in the directory `./images` to random standard UUIDs while keeping their original extensions:
```bash
python3 rename.py --dir ./images --uuid
```
Or to use hex UUIDs without dashes:
```bash
python3 rename.py --dir ./images --uuid-hex
```

---

## Safety and Conflict Handling

If the script detects conflicts, it will halt execution and display an error message:
1. **Duplicate Target Name**: When two files in the batch would end up with the exact same name (e.g., trying to rename two different files to `duplicate_[num]` but omitting the number tag).
2. **File Already Exists**: When a file is being renamed to a filename that already exists in the folder and is not part of the current rename queue.
