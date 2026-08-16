# Photo & Video Management Utilities

A collection of command-line utilities for managing photo and video files, including duplicate detection and smart copying.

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

Finds and moves duplicate photos/videos to a `_duplicates` directory within each scanned directory.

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
- `-r`: Recursive mode - scans entire directory tree
- `-h`: Show help message
- `target_dir`: Directory to scan (defaults to current directory)

**Behavior:**
- Creates a `_duplicates` directory in each scanned directory
- Moves duplicate files (by content hash) to `_duplicates`
- Excludes `_duplicates` directories from scanning in recursive mode

### 2. copy.py - Smart Copy

Copies files from source to target directory, skipping files that already exist in the target.

**Usage:**
```bash
# Copy files from source to target
python src/copy.py /path/to/source /path/to/target

# Show help
python src/copy.py -h
```

**Options:**
- `-h`: Show help message
- `source_dir`: Source directory path
- `target_dir`: Target directory path

**Behavior:**
- Only copies files that don't already exist in target directory
- Works on specified directories only (no recursion)
- Preserves file metadata

## Testing

```bash
# Run all tests
python -m pytest tests/

# Run with verbose output
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_dedup.py -v
```

## Requirements

- Python 3.7+
- No external dependencies (uses standard library only)