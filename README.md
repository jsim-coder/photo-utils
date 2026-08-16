# Photo & Video Management Utilities

A collection of command-line utilities for managing photo and video files, including duplicate detection and smart copying with recursive directory support.

## Project Structure

```
photo_manager/
├── README.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── dedup.py
│   └── copy.py
└── tests/
    ├── __init__.py
    ├── test_dedup.py
    └── test_copy.py
```

## Installation

```bash
pip install -r requirements.txt
```

## Utilities

### 1. dedup.py - Duplicate Photo Finder

Finds and moves duplicate photos/videos to a `_duplicates` directory within each scanned directory. Uses SHA-256 content hashing to identify true duplicates.

**Usage:**
```bash
# Current directory (non-recursive)
python src/dedup.py

# Specific directory (non-recursive)
python src/dedup.py /path/to/photos

# Recursive directory tree
python src/dedup.py -r /path/to/photos

# Show help
python src/dedup.py -h
```

**Options:**
- `-r`, `--recursive`: Scan directory tree recursively
- `-h`, `--help`: Show help message
- `target_dir`: Directory to scan (defaults to current directory)

**Behavior:**
- Creates a `_duplicates` directory in each scanned directory
- Moves duplicate files (by content hash) to `_duplicates`
- Keeps the first occurrence of each file, moves subsequent duplicates
- Handles filename conflicts in `_duplicates` by appending `_1`, `_2`, etc.
- Excludes `_duplicates` directories from scanning in recursive mode
- Only processes common photo/video formats: JPG, PNG, GIF, BMP, TIFF, WEBP, HEIC, RAW, MP4, MOV, AVI, MKV, WMV, etc.

**Examples:**
```bash
# Scan current directory
python src/dedup.py

# Scan specific directory
python src/dedup.py /Users/username/Pictures

# Scan entire directory tree recursively
python src/dedup.py -r /Users/username/Pictures
```

### 2. copy.py - Smart Copy

Copies files from source to target directory, skipping files that already exist in the target. Supports both single-directory and recursive modes.

**Usage:**
```bash
# Single directory (non-recursive)
python src/copy.py /path/to/source /path/to/target

# Recursive copy with all subdirectories
python src/copy.py -r /path/to/source /path/to/target

# Show help
python src/copy.py -h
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
python src/copy.py /source/photos /backup/photos

# Copy entire directory tree recursively
python src/copy.py -r /source/photos /backup/photos

# Create backup of entire photo library
python src/copy.py -r /Users/username/Pictures /Volumes/Backup/Pictures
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

After `python copy.py -r /source /target`:
```
/target/
├── photo1.jpg
├── photo2.jpg
└── vacation/
    └── beach.jpg
```

Note: `_duplicates` directories are automatically excluded, and the `vacation/` subdirectory is created automatically.

## Testing

```bash
# Install test dependencies (optional)
pip install pytest

# Run all tests
python -m pytest tests/

# Run with verbose output
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_dedup.py -v
python -m pytest tests/test_copy.py -v

# Run with coverage report (if pytest-cov installed)
python -m pytest tests/ --cov=src
```

## Test Coverage

The test suite includes 40+ test cases covering:

**dedup.py tests:**
- File hash calculation and consistency
- Media file detection (various extensions)
- Duplicate detection in directories
- Moving duplicates to `_duplicates` directory
- Recursive vs non-recursive scanning
- Exclusion of `_duplicates` directories
- Edge cases (empty directories, permissions)

**copy.py tests:**
- Single directory copy operations
- Recursive directory traversal
- Skipping existing files
- Automatic subdirectory creation
- `_duplicates` directory exclusion
- File metadata preservation
- Special characters and unicode filenames
- Deeply nested directory structures
- Error handling and edge cases

## Requirements

- Python 3.7+
- No external dependencies required (uses Python standard library only)
- Optional: pytest for running tests

## Common Workflows

### Workflow 1: Organize Photo Library
```bash
# First, remove duplicates from your photo library
python src/dedup.py -r /path/to/photos

# Then, backup to external drive (only new/unique files)
python src/copy.py -r /path/to/photos /Volumes/Backup/photos
```

### Workflow 2: Merge Multiple Photo Directories
```bash
# Copy from multiple sources to a central location
python src/copy.py -r /source1 /central/photos
python src/copy.py -r /source2 /central/photos
# (existing files will be skipped automatically)
```

### Workflow 3: Incremental Backup
```bash
# Run periodic backups - only new files are copied
python src/copy.py -r /home/user/Pictures /backup/Pictures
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
- In dedup.py, duplicate files in `_duplicates` are renamed with `_1`, `_2` suffixes if needed

## License

MIT License - Feel free to use and modify for your needs.