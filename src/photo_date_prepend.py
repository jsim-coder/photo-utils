#!/usr/bin/env python3
"""
Date Prepend Utility

This utility prepends the date taken (from EXIF metadata) to photo/video filenames.
It recursively processes directories and intelligently handles existing date prefixes.
Only uses dates from image metadata - no fallback to file modification time.

Usage:
    python photo_date_prepend.py [-r] [-h] [target_dir]

Options:
    -r, --recursive    Process files recursively through subdirectories
    -h, --help         Show this help message
    target_dir         Directory to process (defaults to current directory)

Examples:
    python photo_date_prepend.py                    # Process current directory
    python photo_date_prepend.py /path/to/photos    # Process specific directory
    python photo_date_prepend.py -r /path/to/photos # Process recursively
"""

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

# Try to import PIL for EXIF reading
try:
    from PIL import Image
    from PIL.ExifTags import GPSTAGS
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Try to import exifread as alternative
try:
    import exifread
    EXIFREAD_AVAILABLE = True
except ImportError:
    EXIFREAD_AVAILABLE = False

# Common photo and video file extensions
MEDIA_EXTENSIONS = {
    # Images
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.webp', '.heic', '.heif',
    '.raw', '.cr2', '.nef', '.arw', '.dng', '.orf', '.rw2',
    # Videos
    '.mp4', '.mov', '.avi', '.mkv', '.wmv', '.flv', '.webm', '.m4v', '.3gp', '.3g2'
}

# Date pattern: YYYYMMDD at start of filename
DATE_PATTERN = re.compile(r'^(\d{8})_')


def is_media_file(file_path: Path) -> bool:
    """
    Check if a file is a photo or video based on extension.
    
    Args:
        file_path: Path to check
    
    Returns:
        True if file has a media extension, False otherwise
    """
    return file_path.suffix.lower() in MEDIA_EXTENSIONS


def get_exif_date(file_path: Path) -> Optional[datetime]:
    """
    Extract date taken from image EXIF metadata.
    Only returns date if found in image properties - no fallbacks.
    
    Args:
        file_path: Path to the image file
    
    Returns:
        datetime object if date found in EXIF, None otherwise
    """
    if not PIL_AVAILABLE and not EXIFREAD_AVAILABLE:
        print(f"Warning: No EXIF library available. Install Pillow or exifread.", file=sys.stderr)
        return None
    
    try:
        # Try PIL first
        if PIL_AVAILABLE:
            with Image.open(file_path) as img:
                exif_data = img._getexif()
                if exif_data:
                    # Tag 306 is DateTime, 37520 is DateTimeOriginal, 34665 is ExifOffset
                    for tag_id, value in exif_data.items():
                        tag = GPSTAGS.get(tag_id, tag_id)
                        if tag in [306, 37520, 34665]:  # DateTime, DateTimeOriginal, ExifOffset
                            try:
                                # EXIF date format: "YYYY:MM:DD HH:MM:SS"
                                date_str = str(value)
                                if len(date_str) >= 10:
                                    # Handle both "YYYY:MM:DD" and "YYYY:MM:DD HH:MM:SS"
                                    date_part = date_str[:10].replace(':', '-')
                                    time_part = date_str[11:19] if len(date_str) > 10 else "00:00:00"
                                    dt = datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
                                    return dt
                            except (ValueError, TypeError):
                                continue
        
        # Try exifread as alternative
        if EXIFREAD_AVAILABLE:
            try:
                exif = exifread.ExifRead(str(file_path))
                # Try DateTimeOriginal first, then DateTime
                for tag in ['EXIF DateTimeOriginal', 'EXIF DateTime', 'Image DateTime']:
                    if tag in exif:
                        date_str = str(exif[tag])
                        if len(date_str) >= 10:
                            date_part = date_str[:10].replace(':', '-')
                            time_part = date_str[11:19] if len(date_str) > 10 else "00:00:00"
                            dt = datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
                            return dt
            except Exception:
                pass
        
        return None
    except Exception as e:
        print(f"Warning: Could not read EXIF from {file_path}: {e}", file=sys.stderr)
        return None


def extract_existing_date(filename: str) -> Optional[str]:
    """
    Extract existing date prefix from filename if present.
    
    Args:
        filename: Filename to check
    
    Returns:
        Date string in YYYYMMDD format if found, None otherwise
    """
    match = DATE_PATTERN.match(filename)
    if match:
        return match.group(1)
    return None


def format_date_for_filename(dt: datetime) -> str:
    """
    Format datetime as YYYYMMDD for filename prefix.
    
    Args:
        dt: datetime object
    
    Returns:
        String in YYYYMMDD format
    """
    return dt.strftime("%Y%m%d")


def prepend_date_to_file(file_path: Path, dry_run: bool = False) -> Tuple[bool, str]:
    """
    Prepend date to filename if needed.
    Only uses dates from image EXIF metadata - no fallback to file dates.
    
    Args:
        file_path: Path to the file
        dry_run: If True, don't actually rename, just report what would happen
    
    Returns:
        Tuple of (success, message)
    """
    # Get file date from EXIF only (no fallback)
    file_date = get_exif_date(file_path)
    
    if not file_date:
        return False, f"Skipped (no EXIF date): {file_path.name}"
    
    # Format date for filename
    date_str = format_date_for_filename(file_date)
    
    # Check existing filename
    existing_date = extract_existing_date(file_path.name)
    
    # Determine action
    if existing_date:
        if existing_date == date_str:
            # Date matches - skip
            return False, f"Skipped (date matches): {file_path.name}"
        else:
            # Date exists but doesn't match - prepend new date
            # Remove existing date prefix first
            name_without_date = DATE_PATTERN.sub('', file_path.name)
            new_name = f"{date_str}_{name_without_date}"
    else:
        # No existing date - prepend
        new_name = f"{date_str}_{file_path.name}"
    
    # Check if new name already exists
    new_path = file_path.parent / new_name
    if new_path.exists() and new_path != file_path:
        return False, f"Skipped (target exists): {new_name}"
    
    # Rename the file
    if not dry_run:
        try:
            file_path.rename(new_path)
            return True, f"Renamed: {file_path.name} -> {new_name}"
        except (IOError, OSError) as e:
            return False, f"Error renaming {file_path.name}: {e}"
    else:
        return True, f"Would rename: {file_path.name} -> {new_name}"


def process_directory(directory: Path, recursive: bool = False, dry_run: bool = False) -> Tuple[int, int, int]:
    """
    Process files in directory, prepending dates to filenames.
    Only processes files with valid EXIF dates.
    
    Args:
        directory: Directory to process
        recursive: If True, process subdirectories recursively
        dry_run: If True, don't actually rename files
    
    Returns:
        Tuple of (renamed_count, skipped_count, failed_count)
    """
    renamed_count = 0
    skipped_count = 0
    failed_count = 0
    
    if recursive:
        # Walk directory tree
        for root, dirs, files in os.walk(directory):
            root_path = Path(root)
            
            # Process files in this directory
            for filename in files:
                file_path = root_path / filename
                
                # Skip non-media files
                if not is_media_file(file_path):
                    continue
                
                # Process the file
                success, message = prepend_date_to_file(file_path, dry_run)
                print(message)
                
                if success:
                    renamed_count += 1
                else:
                    if "Error" in message:
                        failed_count += 1
                    else:
                        skipped_count += 1
    else:
        # Single directory only
        for item in directory.iterdir():
            if not item.is_file():
                continue
            
            # Skip non-media files
            if not is_media_file(item):
                continue
            
            # Process the file
            success, message = prepend_date_to_file(item, dry_run)
            print(message)
            
            if success:
                renamed_count += 1
            else:
                if "Error" in message:
                    failed_count += 1
                else:
                    skipped_count += 1
    
    return renamed_count, skipped_count, failed_count


def check_dependencies():
    """
    Check if required dependencies are available.
    
    Returns:
        True if dependencies are available, False otherwise
    """
    if not PIL_AVAILABLE and not EXIFREAD_AVAILABLE:
        print("Error: No EXIF reading library available.", file=sys.stderr)
        print("Install Pillow or exifread for EXIF support:", file=sys.stderr)
        print("  pip install Pillow", file=sys.stderr)
        print("  or", file=sys.stderr)
        print("  pip install exifread", file=sys.stderr)
        print("\nThis utility requires EXIF data to prepend dates.", file=sys.stderr)
        sys.exit(1)
    return True


def main():
    """Main entry point for the photo_date_prepend utility."""
    parser = argparse.ArgumentParser(
        description='Prepend date taken (from EXIF) to photo/video filenames. Only uses EXIF dates.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python photo_date_prepend.py                    # Process current directory
  python photo_date_prepend.py /path/to/photos    # Process specific directory
  python photo_date_prepend.py -r /path/to/photos # Process recursively

Notes:
  - Reads date ONLY from EXIF metadata (DateTimeOriginal)
  - Does NOT use file modification dates
  - Skips files without EXIF date information
  - Skips files already prefixed with correct date
  - Updates existing date prefix if date differs
  - Format: YYYYMMDD_filename.ext
  
Requirements:
  - Pillow or exifread library required
  - Install: pip install Pillow
        """
    )
    
    parser.add_argument(
        '-r', '--recursive',
        action='store_true',
        help='Process files recursively through subdirectories'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be renamed without actually renaming'
    )
    
    parser.add_argument(
        'target_dir',
        nargs='?',
        default='.',
        help='Directory to process (default: current directory)'
    )
    
    args = parser.parse_args()
    
    target_dir = Path(args.target_dir).resolve()
    
    if not target_dir.exists():
        print(f"Error: Directory does not exist: {target_dir}", file=sys.stderr)
        sys.exit(1)
    
    if not target_dir.is_dir():
        print(f"Error: Not a directory: {target_dir}", file=sys.stderr)
        sys.exit(1)
    
    # Check dependencies (will exit if not available)
    check_dependencies()
    
    print(f"Processing: {target_dir}")
    print(f"Mode: {'Recursive' if args.recursive else 'Single directory'}")
    print(f"Dry run: {args.dry_run}")
    print("-" * 50)
    
    renamed, skipped, failed = process_directory(target_dir, args.recursive, args.dry_run)
    
    print("-" * 50)
    print(f"Complete. Renamed: {renamed}, Skipped: {skipped}, Failed: {failed}")
    
    if failed > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()