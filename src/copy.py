#!/usr/bin/env python3
"""
Smart Copy Utility

This utility copies files from a source directory to a target directory,
skipping files that already exist in the target directory.

Usage:
    python copy.py [-h] source_dir target_dir

Options:
    -h, --help     Show this help message
    source_dir     Source directory path
    target_dir     Target directory path

Examples:
    python copy.py /path/to/source /path/to/target
"""

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import List, Set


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


def copy_new_files(source_dir: Path, target_dir: Path) -> tuple:
    """
    Copy files from source to target, skipping existing files.
    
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
            # Skip directories
            if item.is_dir():
                continue
            
            # Check if file already exists in target
            if item.name in existing_files:
                print(f"Skipping (exists): {item.name}")
                skipped_count += 1
                continue
            
            # Copy the file
            try:
                dest_path = target_dir / item.name
                shutil.copy2(str(item), str(dest_path))
                print(f"Copied: {item.name}")
                copied_count += 1
            except (IOError, OSError) as e:
                print(f"Error copying {item.name}: {e}", file=sys.stderr)
                failed_count += 1
    
    except PermissionError:
        print(f"Error: Permission denied accessing {source_dir}", file=sys.stderr)
        failed_count += 1
    
    return copied_count, skipped_count, failed_count


def main():
    """Main entry point for the copy utility."""
    parser = argparse.ArgumentParser(
        description='Copy files from source to target directory, skipping existing files.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python copy.py /path/to/source /path/to/target
        """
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
    print("-" * 50)
    
    copied, skipped, failed = copy_new_files(source_dir, target_dir)
    
    print("-" * 50)
    print(f"Complete. Copied: {copied}, Skipped: {skipped}, Failed: {failed}")
    
    if failed > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()