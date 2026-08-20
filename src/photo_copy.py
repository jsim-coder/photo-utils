#!/usr/bin/env python3
"""
Smart Copy Utility

This utility copies files from a source directory to a target directory,
skipping files that already exist in the target. Supports both
single-directory and recursive modes.

Usage:
    python photo_copy.py [-r] [-h] source_dir target_dir

Options:
    -r, --recursive    Copy files recursively through subdirectories
    -h, --help         Show this help message
    source_dir         Source directory path
    target_dir         Target directory path

Examples:
    python photo_copy.py /path/to/source /path/to/target        # Single directory
    python photo_copy.py -r /path/to/source /path/to/target     # Recursive copy
"""

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import Set, Tuple


def get_existing_files(directory: Path) -> Set[str]:
    """
    Get set of filenames in a directory.
    
    Args:
        directory: Path to the directory
    
    Returns:
        Set of filenames (not full paths)
    """
    try:
        return {item.name for item in directory.iterdir() if item.is_file()}
    except PermissionError:
        print(f"Warning: Permission denied accessing {directory}", file=sys.stderr)
        return set()
    except FileNotFoundError:
        return set()


def copy_files_in_directory(source_dir: Path, target_dir: Path) -> Tuple[int, int, int]:
    """
    Copy files from source to target directory, skipping existing files.
    Only processes files in the specified directories (not recursive).
    
    Args:
        source_dir: Source directory path
        target_dir: Target directory path
    
    Returns:
        Tuple of (copied_count, skipped_count, failed_count)
    """
    copied_count = 0
    skipped_count = 0
    failed_count = 0
    
    # Get existing files in target directory
    existing_files = get_existing_files(target_dir)
    
    # Iterate through source directory
    try:
        for item in source_dir.iterdir():
            # Skip directories (they're handled separately in recursive mode)
            if item.is_dir():
                continue
            
            # Check if file already exists in target
            if item.name in existing_files:
                print(f"  Skipping (exists): {item.name}")
                skipped_count += 1
                continue
            
            # Copy the file
            try:
                dest_path = target_dir / item.name
                shutil.copy2(str(item), str(dest_path))
                print(f"  Copied: {item.name}")
                copied_count += 1
            except (IOError, OSError) as e:
                print(f"  Error copying {item.name}: {e}", file=sys.stderr)
                failed_count += 1
    
    except PermissionError:
        print(f"Error: Permission denied accessing {source_dir}", file=sys.stderr)
        failed_count += 1
    
    return copied_count, skipped_count, failed_count


def copy_recursive(source_dir: Path, target_dir: Path) -> Tuple[int, int, int]:
    """
    Recursively copy files from source to target, preserving directory structure.
    Skips files that already exist and ignores _duplicates directories.
    
    Args:
        source_dir: Source directory path
        target_dir: Target directory path
    
    Returns:
        Tuple of (copied_count, skipped_count, failed_count)
    """
    total_copied = 0
    total_skipped = 0
    total_failed = 0
    
    # Walk through source directory tree
    for root, dirs, files in os.walk(source_dir):
        root_path = Path(root)
        
        # Exclude _duplicates directories from traversal
        dirs[:] = [d for d in dirs if d != '_duplicates']
        
        # Calculate relative path from source root
        rel_path = root_path.relative_to(source_dir)
        
        # Calculate corresponding target directory path
        target_subdir = target_dir / rel_path
        
        # Create target subdirectory if it doesn't exist
        if not target_subdir.exists():
            try:
                target_subdir.mkdir(parents=True, exist_ok=True)
                print(f"Created directory: {target_subdir}")
            except (IOError, OSError) as e:
                print(f"Error creating directory {target_subdir}: {e}", file=sys.stderr)
                total_failed += 1
                continue
        
        # Get existing files in target subdirectory
        existing_files = get_existing_files(target_subdir)
        
        # Process files in this directory
        for filename in files:
            source_file = root_path / filename
            
            # Skip if already exists in target
            if filename in existing_files:
                print(f"  Skipping (exists): {filename}")
                total_skipped += 1
                continue
            
            # Copy the file
            try:
                dest_path = target_subdir / filename
                shutil.copy2(str(source_file), str(dest_path))
                print(f"  Copied: {filename}")
                total_copied += 1
            except (IOError, OSError) as e:
                print(f"  Error copying {filename}: {e}", file=sys.stderr)
                total_failed += 1
    
    return total_copied, total_skipped, total_failed


def copy_smart(source_dir: Path, target_dir: Path, recursive: bool = False) -> Tuple[int, int, int]:
    """
    Smart copy files from source to target directory.
    
    Args:
        source_dir: Source directory path
        target_dir: Target directory path
        recursive: If True, copy recursively through subdirectories
    
    Returns:
        Tuple of (copied_count, skipped_count, failed_count)
    """
    if recursive:
        return copy_recursive(source_dir, target_dir)
    else:
        return copy_files_in_directory(source_dir, target_dir)


def main():
    """Main entry point for the photo_copy utility."""
    parser = argparse.ArgumentParser(
        description='Copy files from source to target directory, skipping existing files.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python photo_copy.py /path/to/source /path/to/target        # Single directory
  python photo_copy.py -r /path/to/source /path/to/target     # Recursive copy

Notes:
  - Only copies files that don't already exist in target
  - In recursive mode, preserves directory structure
  - Ignores _duplicates directories in recursive mode
  - Creates target subdirectories as needed in recursive mode
        """
    )
    
    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Copy files recursively through subdirectories'
    )
    
    parser.add_argument(
        'source_dir',
        help='Source directory path'
    )
    
    parser.add_argument(
        'target_dir',
        help='Target directory path'
    )
    
    args = parser.parse_args()
    
    source_dir = Path(args.source_dir).resolve()
    target_dir = Path(args.target_dir).resolve()
    
    # Validate source directory
    if not source_dir.exists():
        print(f"Error: Source directory does not exist: {source_dir}", file=sys.stderr)
        sys.exit(1)
    
    if not source_dir.is_dir():
        print(f"Error: Source is not a directory: {source_dir}", file=sys.stderr)
        sys.exit(1)
    
    # Create target directory if it doesn't exist
    if not target_dir.exists():
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            print(f"Created target directory: {target_dir}")
        except (IOError, OSError) as e:
            print(f"Error creating target directory: {e}", file=sys.stderr)
            sys.exit(1)
    
    if not target_dir.is_dir():
        print(f"Error: Target is not a directory: {target_dir}", file=sys.stderr)
        sys.exit(1)
    
    print(f"Source: {source_dir}")
    print(f"Target: {target_dir}")
    print(f"Mode: {'Recursive' if args.recursive else 'Single directory'}")
    print("-" * 50)
    
    copied, skipped, failed = copy_smart(source_dir, target_dir, args.recursive)
    
    print("-" * 50)
    print(f"Complete. Copied: {copied}, Skipped: {skipped}, Failed: {failed}")
    
    if failed > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()