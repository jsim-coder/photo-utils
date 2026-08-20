#!/usr/bin/env python3
"""
Duplicate Photo/Video Finder and Mover

This utility scans directories for duplicate files based on content hash (SHA-256)
and moves duplicates to a _duplicates subdirectory within each scanned directory.
It can also remove _duplicates directories and their contents.

Usage:
    python photo_dedup.py [-r] [-d] [-h] [target_dir]

Options:
    -r, --recursive    Scan directory tree recursively
    -d, --delete       Remove _duplicates directories and their contents
    -h, --help         Show this help message
    target_dir         Directory to scan (defaults to current directory)

Examples:
    python photo_dedup.py                    # Scan current directory
    python photo_dedup.py /path/to/photos    # Scan specific directory
    python photo_dedup.py -r /path/to/photos # Scan recursively
    python photo_dedup.py -d /path/to/photos # Remove _duplicates at top level
    python photo_dedup.py -r -d /path/to/photos  # Remove all _duplicates recursively
"""

import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, List, Set


# Common photo and video file extensions
MEDIA_EXTENSIONS = {
    # Images
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.heic', '.heif',
    '.raw', '.cr2', '.nef', '.arw', '.dng', '.orf', '.rw2',
    # Videos
    '.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm', '.m4v', '.3gp', '.3g2'
}


def calculate_file_hash(file_path: Path, chunk_size: int = 8192) -> str:
    """
    Calculate SHA-256 hash of a file.
    
    Args:
        file_path: Path to the file
        chunk_size: Size of chunks to read (default 8KB)
    
    Returns:
        Hexadecimal string of the file's SHA-256 hash
    """
    sha256_hash = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(chunk_size), b''):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def is_media_file(file_path: Path) -> bool:
    """
    Check if a file is a photo or video based on extension.
    
    Args:
        file_path: Path to check
    
    Returns:
        True if file has a media extension, False otherwise
    """
    return file_path.suffix.lower() in MEDIA_EXTENSIONS


def find_duplicates_in_directory(directory: Path) -> Dict[str, List[Path]]:
    """
    Find duplicate files in a single directory based on content hash.
    
    Args:
        directory: Path to the directory to scan
    
    Returns:
        Dictionary mapping file hashes to lists of file paths with that hash
    """
    hash_to_files: Dict[str, List[Path]] = {}
    
    try:
        for item in directory.iterdir():
            # Skip directories and the _duplicates folder
            if item.is_dir() or item.name == '_duplicates':
                continue
            
            # Only process media files
            if not is_media_file(item):
                continue
            
            try:
                file_hash = calculate_file_hash(item)
                if file_hash not in hash_to_files:
                    hash_to_files[file_hash] = []
                hash_to_files[file_hash].append(item)
            except (IOError, OSError) as e:
                print(f"Warning: Could not read {item}: {e}", file=sys.stderr)
    
    except PermissionError:
        print(f"Warning: Permission denied accessing {directory}", file=sys.stderr)
    
    return hash_to_files


def move_duplicates(hash_to_files: Dict[str, List[Path]], directory: Path) -> int:
    """
    Move duplicate files to _duplicates subdirectory.
    
    Args:
        hash_to_files: Dictionary mapping hashes to file paths
        directory: Directory containing the files
    
    Returns:
        Number of files moved
    """
    moved_count = 0
    duplicates_dir = directory / '_duplicates'
    
    # Create _duplicates directory if needed
    if not any(len(files) > 1 for files in hash_to_files.values()):
        return 0
    
    duplicates_dir.mkdir(exist_ok=True)
    
    for file_hash, files in hash_to_files.items():
        if len(files) > 1:
            # Keep the first file, move the rest
            for duplicate in files[1:]:
                try:
                    dest_path = duplicates_dir / duplicate.name
                    
                    # Handle name conflicts in _duplicates directory
                    counter = 1
                    while dest_path.exists():
                        stem = duplicate.stem
                        suffix = duplicate.suffix
                        dest_path = duplicates_dir / f"{stem}_{counter}{suffix}"
                        counter += 1
                    
                    shutil.move(str(duplicate), str(dest_path))
                    moved_count += 1
                    print(f"Moved duplicate: {duplicate.name} -> _duplicates/")
                except (IOError, OSError) as e:
                    print(f"Error moving {duplicate}: {e}", file=sys.stderr)
    
    return moved_count


def remove_duplicates_directory(directory: Path) -> int:
    """
    Remove _duplicates directory and all its contents.
    
    Args:
        directory: Directory containing the _duplicates folder
    
    Returns:
        Number of files deleted
    """
    duplicates_dir = directory / '_duplicates'
    
    if not duplicates_dir.exists():
        return 0
    
    if not duplicates_dir.is_dir():
        print(f"Warning: {duplicates_dir} exists but is not a directory", file=sys.stderr)
        return 0
    
    # Count files before deletion
    file_count = 0
    try:
        for item in duplicates_dir.rglob('*'):
            if item.is_file():
                file_count += 1
        
        # Remove the entire _duplicates directory
        shutil.rmtree(duplicates_dir)
        print(f"Removed: {duplicates_dir} ({file_count} files)")
        
    except PermissionError:
        print(f"Error: Permission denied removing {duplicates_dir}", file=sys.stderr)
        return 0
    except (IOError, OSError) as e:
        print(f"Error removing {duplicates_dir}: {e}", file=sys.stderr)
        return 0
    
    return file_count


def scan_directory(directory: Path, recursive: bool = False) -> int:
    """
    Scan directory for duplicates and move them to _duplicates subdirectory.
    
    Args:
        directory: Root directory to scan
        recursive: If True, scan entire directory tree
    
    Returns:
        Total number of duplicate files moved
    """
    total_moved = 0
    
    if recursive:
        # Walk directory tree, excluding _duplicates directories
        for root, dirs, files in os.walk(directory):
            root_path = Path(root)
            
            # Exclude _duplicates directories from traversal
            dirs[:] = [d for d in dirs if d != '_duplicates']
            
            # Process this directory
            hash_to_files = find_duplicates_in_directory(root_path)
            moved = move_duplicates(hash_to_files, root_path)
            total_moved += moved
            
            if moved > 0:
                print(f"  Found {moved} duplicate(s) in {root_path}")
    else:
        # Single directory only
        hash_to_files = find_duplicates_in_directory(directory)
        total_moved = move_duplicates(hash_to_files, directory)
    
    return total_moved


def delete_duplicates_directories(directory: Path, recursive: bool = False) -> int:
    """
    Remove _duplicates directories and their contents.
    
    Args:
        directory: Root directory to process
        recursive: If True, remove _duplicates from all subdirectories
    
    Returns:
        Total number of files deleted
    """
    total_deleted = 0
    
    if recursive:
        # Walk directory tree
        for root, dirs, files in os.walk(directory):
            root_path = Path(root)
            
            # Check if this directory has a _duplicates subdirectory
            duplicates_dir = root_path / '_duplicates'
            if duplicates_dir.exists() and duplicates_dir.is_dir():
                deleted = remove_duplicates_directory(root_path)
                total_deleted += deleted
                
                # Remove from dirs list to prevent walking into it
                if '_duplicates' in dirs:
                    dirs.remove('_duplicates')
    else:
        # Single directory only - only remove top-level _duplicates
        total_deleted = remove_duplicates_directory(directory)
    
    return total_deleted


def main():
    """Main entry point for the photo_dedup utility."""
    parser = argparse.ArgumentParser(
        description='Find and move duplicate photos/videos to _duplicates directory, or remove _duplicates directories.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python photo_dedup.py                         Scan current directory
  python photo_dedup.py /path/to/photos         Scan specific directory
  python photo_dedup.py -r /path/to/photos      Scan recursively
  python photo_dedup.py -d /path/to/photos      Remove _duplicates at top level
  python photo_dedup.py -r -d /path/to/photos   Remove all _duplicates recursively
  python photo_dedup.py -r -d                   Remove _duplicates recursively from current dir

Notes:
  - Use -d to remove _duplicates directories and their contents
  - Combine -r and -d to remove all _duplicates directories recursively
  - Without -r, -d only removes _duplicates at the top level
        """
    )
    
    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Scan directory tree recursively'
    )
    
    parser.add_argument(
        '-d', '--delete',
        action='store_true',
        help='Remove _duplicates directories and their contents'
    )
    
    parser.add_argument(
        'target_dir',
        nargs='?',
        default='.',
        help='Directory to scan (default: current directory)'
    )
    
    args = parser.parse_args()
    
    target_dir = Path(args.target_dir).resolve()
    
    if not target_dir.exists():
        print(f"Error: Directory does not exist: {target_dir}", file=sys.stderr)
        sys.exit(1)
    
    if not target_dir.is_dir():
        print(f"Error: Not a directory: {target_dir}", file=sys.stderr)
        sys.exit(1)
    
    # Delete mode
    if args.delete:
        print(f"Removing _duplicates directories: {target_dir}")
        print(f"Mode: {'Recursive' if args.recursive else 'Top-level only'}")
        print("-" * 50)
        
        total_deleted = delete_duplicates_directories(target_dir, args.recursive)
        
        print("-" * 50)
        print(f"Complete. Removed {total_deleted} file(s) from _duplicates directorie(s).")
        return
    
    # Scan mode (default)
    print(f"Scanning: {target_dir}")
    print(f"Mode: {'Recursive' if args.recursive else 'Single directory'}")
    print("-" * 50)
    
    total_moved = scan_directory(target_dir, args.recursive)
    
    print("-" * 50)
    print(f"Complete. Moved {total_moved} duplicate file(s).")


if __name__ == '__main__':
    main()