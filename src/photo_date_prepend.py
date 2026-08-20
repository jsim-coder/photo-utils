#!/usr/bin/env python3
"""
Photo Date Prepend Utility

This utility prepends the oldest available date (from EXIF metadata or file properties)
to photo/video filenames. It recursively processes directories and intelligently handles
existing date prefixes.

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
from typing import Optional, Tuple, List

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


def get_exif_dates(file_path: Path) -> List[datetime]:
    """
    Extract all available dates from image EXIF metadata.
    
    Args:
        file_path: Path to the image file
    
    Returns:
        List of datetime objects found in EXIF (may be empty)
    """
    dates = []
    
    if not PIL_AVAILABLE and not EXIFREAD_AVAILABLE:
        return dates
    
    try:
        # Try PIL first
        if PIL_AVAILABLE:
            with Image.open(file_path) as img:
                exif_data = img._getexif()
                if exif_data:
                    # Check multiple EXIF date tags
                    # 306 = DateTime, 37520 = DateTimeOriginal, 37521 = DateTimeDigitized
                    date_tags = [306, 37520, 37521]
                    
                    for tag_id, value in exif_data.items():
                        if tag_id in date_tags:
                            try:
                                # EXIF date format: "YYYY:MM:DD HH:MM:SS"
                                date_str = str(value)
                                if len(date_str) >= 10:
                                    date_part = date_str[:10].replace(':', '-')
                                    time_part = date_str[11:19] if len(date_str) > 10 else "00:00:00"
                                    dt = datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
                                    if dt not in dates:
                                        dates.append(dt)
                            except (ValueError, TypeError):
                                continue
        
        # Try exifread as alternative
        if EXIFREAD_AVAILABLE and not dates:
            try:
                exif = exifread.ExifRead(str(file_path))
                # Try multiple date tags
                for tag in ['EXIF DateTimeOriginal', 'EXIF DateTime', 'EXIF DateTimeDigitized', 'Image DateTime']:
                    if tag in exif:
                        date_str = str(exif[tag])
                        if len(date_str) >= 10:
                            date_part = date_str[:10].replace(':', '-')
                            time_part = date_str[11:19] if len(date_str) > 10 else "00:00:00"
                            dt = datetime.strptime(f"{date_part} {time_part}", "%Y-%m-%d %H:%M:%S")
                            if dt not in dates:
                                dates.append(dt)
            except Exception:
                pass
        
        return dates
    except Exception as e:
        print(f"Warning: Could not read EXIF from {file_path}: {e}", file=sys.stderr)
        return dates


def get_file_stat_dates(file_path: Path) -> List[datetime]:
    """
    Get file system dates (created, modified).
    
    Args:
        file_path: Path to the file
    
    Returns:
        List of datetime objects from file stats
    """
    dates = []
    
    try:
        stat = file_path.stat()
        
        # Get modification time (always available)
        mtime = datetime.fromtimestamp(stat.st_mtime)
        dates.append(mtime)
        
        # Get creation time (if available and different)
        try:
            # Windows: st_ctime is creation time
            # Unix: st_ctime is last metadata change
            if os.name == 'nt':  # Windows
                ctime = datetime.fromtimestamp(stat.st_ctime)
                if ctime != mtime and ctime not in dates:
                    dates.append(ctime)
        except (AttributeError, OSError):
            pass
        
        return dates
    except (OSError, IOError):
        return dates


def get_oldest_date(file_path: Path) -> Optional[datetime]:
    """
    Get the oldest available date from all sources (EXIF + file stats).
    
    Args:
        file_path: Path to the file
    
    Returns:
        Oldest datetime found, or None if no dates available
    """
    all_dates = []
    
    # Get EXIF dates
    exif_dates = get_exif_dates(file_path)
    all_dates.extend(exif_dates)
    
    # Get file stat dates
    stat_dates = get_file_stat_dates(file_path)
    all_dates.extend(stat_dates)
    
    # Return oldest date
    if all_dates:
        return min(all_dates)
    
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
    Prepend oldest available date to filename.
    
    Use cases:
    1. No date properties -> Skip file
    2. Has date + existing YYYYMMDD prefix -> Replace with oldest date
    3. Has date + no YYYYMMDD prefix -> Prepend with oldest date
    
    Args:
        file_path: Path to the file
        dry_run: If True, don't actually rename, just report what would happen
    
    Returns:
        Tuple of (success, message)
    """
    # Get oldest date from all sources
    oldest_date = get_oldest_date(file_path)
    
    if not oldest_date:
        return False, f"Skipped (no date properties): {file_path.name}"
    
    # Format date for filename
    date_str = format_date_for_filename(oldest_date)
    
    # Check existing filename
    existing_date = extract_existing_date(file_path.name)
    
    # Determine action based on use cases
    if existing_date:
        # Use case 2: Has date properties + existing date prefix
        if existing_date == date_str:
            # Date matches - skip
            return False, f"Skipped (date matches): {file_path.name}"
        else:
            # Date exists but doesn't match - replace with oldest date
            name_without_date = DATE_PATTERN.sub('', file_path.name)
            new_name = f"{date_str}_{name_without_date}"
            action = f"Replaced date: {existing_date} -> {date_str}"
    else:
        # Use case 3: Has date properties + no existing date prefix
        new_name = f"{date_str}_{file_path.name}"
        action = "Prepended date"
    
    # Check if new name already exists
    new_path = file_path.parent / new_name
    if new_path.exists() and new_path != file_path:
        return False, f"Skipped (target exists): {new_name}"
    
    # Rename the file
    if not dry_run:
        try:
            file_path.rename(new_path)
            return True, f"{action}: {file_path.name} -> {new_name}"
        except (IOError, OSError) as e:
            return False, f"Error renaming {file_path.name}: {e}"
    else:
        return True, f"Would {action.lower()}: {file_path.name} -> {new_name}"


def process_directory(directory: Path, recursive: bool = False, dry_run: bool = False) -> Tuple[int, int, int]:
    """
    Process files in directory, prepending dates to filenames.
    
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
    Check if optional dependencies are available.
    """
    if not PIL_AVAILABLE and not EXIFREAD_AVAILABLE:
        print("Warning: No EXIF library available.", file=sys.stderr)
        print("Install Pillow or exifread for better EXIF support:", file=sys.stderr)
        print("  pip install Pillow", file=sys.stderr)
        print("  or", file=sys.stderr)
        print("  pip install exifread", file=sys.stderr)
        print("Will use file modification dates only.", file=sys.stderr)
        print("-" * 50, file=sys.stderr)


def main():
    """Main entry point for the photo_date_prepend utility."""
    parser = argparse.ArgumentParser(
        description='Prepend oldest available date (EXIF or file) to photo/video filenames.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python photo_date_prepend.py                    # Process current directory
  python photo_date_prepend.py /path/to/photos    # Process specific directory
  python photo_date_prepend.py -r /path/to/photos # Process recursively

Use Cases:
  1. No date properties -> Skip file
  2. Has date + existing YYYYMMDD prefix -> Replace with oldest date
  3. Has date + no YYYYMMDD prefix -> Prepend with oldest date

Notes:
  - Uses oldest date from: EXIF (DateTimeOriginal, DateTime, DateTimeDigitized)
    and file properties (created, modified)
  - Skips files without any date information
  - Skips files already prefixed with correct date
  - Replaces existing date prefix if date differs
  - Format: YYYYMMDD_filename.ext
  
Requirements:
  - Optional: Pillow or exifread for EXIF support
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
    
    # Check dependencies (warning only, not fatal)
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