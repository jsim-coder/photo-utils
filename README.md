# Photo & Video Management Utilities

A collection of command-line utilities for managing photo and video files, including duplicate detection, smart photo_copying with recursive directory support, _duplicates directory cleanup, and date-based filename organization.

## Project Structure

```
photo_manager/
├── README.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── photo_dedup.py
│   ├── photo_copy.py
│   └── photo_date_prepend.py
└── tests/
    ├── __init__.py
    ├── test_photo_dedup.py
    ├── test_photo_photo_copy.py
    └── test_photo_date_prepend.py
```

## Quick Start

### 1. Install Dependencies

```bash
# Install all dependencies (including Pillow for EXIF support)
pip install -r requirements.txt
```

### 2. Run Tests (Optional)

```bash
# Run all tests
python -m pytest tests/ -v
```

### 3. Use the Utilities

```bash
# Find and move duplicates
python src/photo_dedup.py -r /path/to/photos

# Smart photo_copy to backup location
python src/photo_photo_copy.py -r /path/to/photos /path/to/backup

# Prepend EXIF dates to filenames
python src/photo_photo_date_prepend.py -r /path/to/photos
```

## Utilities

### 1. dedup.py - Duplicate Photo Finder

Finds and moves duplicate photos/videos to a `_duplicates` directory within each scanned directory. Uses SHA-256 content hashing to identify true duplicates. Can also remove `_duplicates` directories and their contents.

**Usage:**
```bash
# Current directory (non-recursive)
python src/photo_dedup.py

# Specific directory (non-recursive)
python src/photo_dedup.py /path/to/photos

# Recursive directory tree
python src/photo_dedup.py -r /path/to/photos

# Remove _duplicates at top level only
python src/photo_dedup.py -d /path/to/photos

# Remove all _duplicates recursively
python src/photo_dedup.py -r -d /path/to/photos

# Show help
python src/photo_dedup.py -h
```

**Options:**
- `-r`, `--recursive`: Scan directory tree recursively
- `-d`, `--delete`: Remove `_duplicates` directories and their contents
- `-h`, `--help`: Show help message
- `target_dir`: Directory to scan (defaults to current directory)

**Behavior:**

*Scan mode (default):*
- Creates a `_duplicates` directory in each scanned directory
- Moves duplicate files (by content hash) to `_duplicates`
- Keeps the first occurrence of each file, moves subsequent duplicates
- Handles filename conflicts in `_duplicates` by appending `_1`, `_2`, etc.
- Excludes `_duplicates` directories from scanning in recursive mode
- Only processes common photo/video formats: JPG, PNG, GIF, BMP, TIFF, WEBP, HEIC, RAW, MP4, MOV, AVI, MKV, WMV, etc.

*Delete mode (`-d` switch):*
- Removes `_duplicates` directories and all their contents
- Without `-r`: Only removes `_duplicates` at the top level of target directory
- With `-r`: Recursively removes all `_duplicates` directories throughout the tree
- Reports the total number of files deleted

**Examples:**
```bash
# Scan current directory for duplicates
python src/photo_dedup.py

# Scan specific directory
python src/photo_dedup.py /Users/username/Pictures

# Scan entire directory tree recursively
python src/photo_dedup.py -r /Users/username/Pictures

# Remove _duplicates at top level only
python src/photo_dedup.py -d /Users/username/Pictures

# Remove all _duplicates directories recursively
python src/photo_dedup.py -r -d /Users/username/Pictures
```

### 2. photo_copy.py - Smart photo_copy

Copies files from source to target directory, skipping files that already exist in the target. Supports both single-directory and recursive modes.

**Usage:**
```bash
# Single directory (non-recursive)
python src/photo_copy.py /path/to/source /path/to/target

# Recursive photo_copy with all subdirectories
python src/photo_copy.py -r /path/to/source /path/to/target

# Show help
python src/photo_copy.py -h
```

**Options:**
- `-r`, `--recursive`: Copy files recursively through subdirectories
- `-h`, `--help`: Show help message
- `source_dir`: Source directory path
- `target_dir`: Target directory path

**Behavior:**
- Only copies files that don't already exist in target directory
- **Non-recursive mode** (default): Works on specified directories only
- **Recursive mode** (`-r`): 
  - Iterates through all subdirectories
  - Preserves directory structure in target
  - Creates target subdirectories automatically as needed
  - Ignores `_duplicates` directories at all levels
- Preserves file metadata (timestamps, attributes) using `shutil.copy2()`
- Provides detailed reporting: copied, skipped, and failed counts

**Examples:**
```bash
# Copy single directory (non-recursive)
python src/photo_copy.py /source/photos /backup/photos

# Copy entire directory tree recursively
python src/photo_copy.py -r /source/photos /backup/photos

# Create backup of entire photo library
python src/photo_copy.py -r /Users/username/Pictures /Volumes/Backup/Pictures
```

**Example Directory Structure:**

Before:
```
/source/
├── photo1.jpg
├── photo2.jpg
├── _duplicates/
│   └── dup1.jpg
└── vacation/
    ├── beach.jpg
    └── _duplicates/
        └── dup2.jpg
```

After `python photo_copy.py -r /source /target`:
```
/target/
├── photo1.jpg
├── photo2.jpg
└── vacation/
    └── beach.jpg
```

Note: `_duplicates` directories are automatically excluded, and the `vacation/` subdirectory is created automatically.

### 3. photo_date_prepend.py - Date Filename Prepend

Prepends the date taken (from EXIF metadata) to photo/video filenames in YYYYMMDD format. Intelligently handles existing date prefixes.

**⚠️ Requires:** Pillow library for EXIF metadata reading

**Usage:**
```bash
# Current directory (non-recursive)
python src/photo_date_prepend.py

# Specific directory (non-recursive)
python src/photo_date_prepend.py /path/to/photos

# Recursive directory tree
python src/photo_date_prepend.py -r /path/to/photos

# Preview changes without renaming (dry run)
python src/photo_date_prepend.py -r --dry-run /path/to/photos

# Show help
python src/photo_date_prepend.py -h
```

**Options:**
- `-r`, `--recursive`: Process files recursively through subdirectories
- `--dry-run`: Show what would be renamed without actually renaming
- `-h`, `--help`: Show help message
- `target_dir`: Directory to process (defaults to current directory)

**Behavior:**
- Reads date ONLY from EXIF metadata (DateTimeOriginal tag)
- **Does NOT use file modification dates** - skips files without EXIF
- Skips files already prefixed with correct date (YYYYMMDD)
- Replaces existing date prefix if it differs from EXIF date
- Format: `YYYYMMDD_filename.ext`
- Only processes common photo/video formats
- **Requires:** `pip install Pillow`

**Examples:**
```bash
# Process current directory
python src/photo_date_prepend.py

# Process specific directory
python src/photo_date_prepend.py /Users/username/Pictures

# Process entire directory tree recursively
python src/photo_date_prepend.py -r /Users/username/Pictures

# Preview changes first (recommended)
python src/photo_date_prepend.py -r --dry-run /Users/username/Pictures
```

**Filename Examples:**

Before:
```
photo.jpg
IMG_1234.jpg
20231225_correct.jpg      # Already has correct date
20240101_wrong.jpg        # Has wrong date
```

After (assuming photo taken on 2023-12-25):
```
20231225_photo.jpg
20231225_IMG_1234.jpg
20231225_correct.jpg      # Unchanged (correct date)
20231225_wrong.jpg        # Date corrected
```

**Dependencies:**
```bash
# Install Pillow for EXIF support (required)
pip install Pillow
```

## Installation

### Full Installation (All Utilities)

```bash
# Install all dependencies including Pillow for EXIF support
pip install -r requirements.txt
```

### Minimal Installation (photo_dedup.py and photo_copy.py only)

```bash
# These utilities work with Python standard library only
# No installation required beyond Python 3.7+
```

### photo_date_prepend.py Only

```bash
# Install Pillow for EXIF metadata reading
pip install Pillow
```

## Testing

```bash
# Install test dependencies
pip install pytest

# Run all tests
python -m pytest tests/

# Run with verbose output
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_photo_dedup.py -v
python -m pytest tests/test_photo_copy.py -v
python -m pytest tests/test_photo_date_prepend.py -v

# Run with coverage report (if pytest-cov installed)
python -m pytest tests/ --cov=src
```

## Test Coverage

The test suite includes 60+ test cases covering:

**photo_dedup.py tests:**
- File hash calculation and consistency
- Media file detection (various extensions)
- Duplicate detection in directories
- Moving duplicates to `_duplicates` directory
- Removing `_duplicates` directories (single and recursive)
- Recursive vs non-recursive scanning
- Exclusion of `_duplicates` directories
- Edge cases (empty directories, permissions, nested structures)
- Integration tests for complete workflows

**photo_copy.py tests:**
- Single directory copy operations
- Recursive directory traversal
- Skipping existing files
- Automatic subdirectory creation
- `_duplicates` directory exclusion
- File metadata preservation
- Special characters and unicode filenames
- Deeply nested directory structures
- Error handling and edge cases

**photo_date_prepend.py tests:**
- EXIF date extraction
- Filename date prefix detection
- Date formatting
- Prepending dates to filenames
- Skipping files with correct dates
- Replacing incorrect dates
- Non-media file filtering
- Recursive processing
- Edge cases (special characters, complex filenames)
- Files without EXIF data (properly skipped)

## Requirements

- **Python 3.7+**
- **Pillow** (for photo_date_prepend.py EXIF reading) - `pip install Pillow`
- **Optional:** pytest for running tests

## Common Workflows

### Workflow 1: Organize Photo Library
```bash
# First, remove duplicates from your photo library
python src/photo_dedup.py -r /path/to/photos

# Then, backup to external drive (only new/unique files)
python src/copy.py -r /path/to/photos /Volumes/Backup/photos
```

### Workflow 2: Merge Multiple Photo Directories
```bash
# photo_copy from multiple sources to a central location
python src/photo_copy.py -r /source1 /central/photos
python src/photo_copy.py -r /source2 /central/photos
# (existing files will be skipped automatically)
```

### Workflow 3: Incremental Backup
```bash
# Run periodic backups - only new files are copied
python src/photo_copy.py -r /home/user/Pictures /backup/Pictures
```

### Workflow 4: Clean Up _duplicates Directories
```bash
# Remove _duplicates from top level only
python src/photo_dedup.py -d /path/to/photos

# Remove ALL _duplicates directories recursively
python src/photo_dedup.py -r -d /path/to/photos

# Clean up current directory tree
python src/photo_dedup.py -r -d
```

### Workflow 5: Organize by Date Taken
```bash
# Preview what would be renamed
python src/photo_date_prepend.py -r --dry-run /path/to/photos

# Apply date prefixes to all photos (only those with EXIF dates)
python src/photo_date_prepend.py -r /path/to/photos

# Then organize by date
python src/photo_dedup.py -r /path/to/photos
```

### Workflow 6: Complete Photo Library Cleanup
```bash
# 1. Remove duplicates
python src/photo_dedup.py -r /path/to/photos

# 2. Prepend dates to remaining photos (only those with EXIF)
python src/photo_date_prepend.py -r /path/to/photos

# 3. Backup to external drive
python src/photo_copy.py -r /path/to/photos /Volumes/Backup/photos
```

## Troubleshooting

**Permission errors:**
- Ensure you have read access to source directories
- Ensure you have write access to target directories
- On macOS/Linux, you may need to use `sudo` for system directories

**Large directories:**
- For very large directories (10,000+ files), processing may take time
- The `-r` switch processes directories depth-first
- Progress is shown in real-time as files are processed

**File conflicts:**
- If a file with the same name exists in target, it's skipped (not overwritten)
- In photo_dedup.py, duplicate files in `_duplicates` are renamed with `_1`, `_2` suffixes if needed

**_duplicates removal:**
- The `-d` switch permanently deletes files without confirmation
- Always review `_duplicates` contents before deleting if unsure
- Consider backing up before using `-r -d` on large directory trees

**photo_date_prepend.py - No EXIF data:**
- Some images (screenshots, edited photos, web downloads) may not have EXIF dates
- These files are **skipped** (not renamed)
- Install Pillow: `pip install Pillow`
- Use `--dry-run` to see which files will be processed

**photo_date_prepend.py - Wrong dates:**
- EXIF dates can be incorrect if camera clock was wrong
- Check a few files with `--dry-run` before processing entire collection
- Manually verify important files

**photo_date_prepend.py - Import errors:**
- Error: "No module named 'PIL'"
- Solution: `pip install Pillow`

## Safety Notes

⚠️ **Important:** 
- The `-d` (delete) switch in photo_dedup.py permanently removes files without confirmation
- Always review `_duplicates` directories before deleting
- Use `--dry-run` with photo_date_prepend.py to preview changes first
- Consider backing up before bulk operations on large collections
- Test on a small directory first if unsure

## License

MIT License - Feel free to use and modify for your needs.