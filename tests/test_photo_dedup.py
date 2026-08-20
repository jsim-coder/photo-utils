#!/usr/bin/env python3
"""
Test suite for photo_dedup.py utility

Tests duplicate detection, moving, and _duplicates directory removal functionality.
"""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from photo_dedup import (
    calculate_file_hash,
    is_media_file,
    find_duplicates_in_directory,
    move_duplicates,
    scan_directory,
    remove_duplicates_directory,
    delete_duplicates_directories,
    MEDIA_EXTENSIONS
)


class TestCalculateFileHash(unittest.TestCase):
    """Test file hash calculation."""
    
    def setUp(self):
        """Create temporary test files."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = Path(self.temp_dir) / 'test.txt'
        self.test_file.write_text('Hello, World!')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_hash_consistency(self):
        """Same file should produce same hash."""
        hash1 = calculate_file_hash(self.test_file)
        hash2 = calculate_file_hash(self.test_file)
        self.assertEqual(hash1, hash2)
    
    def test_hash_uniqueness(self):
        """Different content should produce different hash."""
        hash1 = calculate_file_hash(self.test_file)
        
        # Modify file content
        self.test_file.write_text('Different content')
        hash2 = calculate_file_hash(self.test_file)
        
        self.assertNotEqual(hash1, hash2)
    
    def test_hash_format(self):
        """Hash should be 64-character hex string (SHA-256)."""
        file_hash = calculate_file_hash(self.test_file)
        self.assertEqual(len(file_hash), 64)
        self.assertTrue(all(c in '0123456789abcdef' for c in file_hash))


class TestIsMediaFile(unittest.TestCase):
    """Test media file detection."""
    
    def test_image_extensions(self):
        """Should detect common image extensions."""
        image_files = [
            'photo.jpg', 'image.JPEG', 'picture.PNG',
            'graphic.gif', 'bitmap.BMP', 'photo.webp'
        ]
        for filename in image_files:
            with self.subTest(filename=filename):
                self.assertTrue(is_media_file(Path(filename)))
    
    def test_video_extensions(self):
        """Should detect common video extensions."""
        video_files = [
            'video.mp4', 'movie.MOV', 'clip.avi',
            'recording.mkv', 'stream.webm'
        ]
        for filename in video_files:
            with self.subTest(filename=filename):
                self.assertTrue(is_media_file(Path(filename)))
    
    def test_non_media_extensions(self):
        """Should reject non-media files."""
        non_media_files = [
            'document.txt', 'script.py', 'data.csv',
            'archive.zip', 'readme.md'
        ]
        for filename in non_media_files:
            with self.subTest(filename=filename):
                self.assertFalse(is_media_file(Path(filename)))
    
    def test_case_insensitive(self):
        """Extension detection should be case-insensitive."""
        self.assertTrue(is_media_file(Path('photo.JPG')))
        self.assertTrue(is_media_file(Path('photo.jpg')))
        self.assertTrue(is_media_file(Path('photo.JpG')))


class TestFindDuplicatesInDirectory(unittest.TestCase):
    """Test duplicate detection in directories."""
    
    def setUp(self):
        """Create temporary test directory with files."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create duplicate files
        self.file1 = self.test_dir / 'photo1.jpg'
        self.file2 = self.test_dir / 'photo2.jpg'
        self.file3 = self.test_dir / 'photo3.jpg'
        
        # file1 and file2 are duplicates
        self.file1.write_text('Duplicate content')
        self.file2.write_text('Duplicate content')
        self.file3.write_text('Unique content')
        
        # Create a non-media file
        self.txt_file = self.test_dir / 'readme.txt'
        self.txt_file.write_text('Not a media file')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_finds_duplicates(self):
        """Should find duplicate files."""
        hash_to_files = find_duplicates_in_directory(self.test_dir)
        
        # Find the hash with multiple files
        duplicate_hashes = [h for h, files in hash_to_files.items() if len(files) > 1]
        self.assertEqual(len(duplicate_hashes), 1)
    
    def test_groups_by_hash(self):
        """Files with same content should be grouped."""
        hash_to_files = find_duplicates_in_directory(self.test_dir)
        
        # Find the duplicate group
        for files in hash_to_files.values():
            if len(files) > 1:
                self.assertEqual(len(files), 2)
                self.assertIn(self.file1, files)
                self.assertIn(self.file2, files)
    
    def test_excludes_non_media(self):
        """Should not include non-media files."""
        hash_to_files = find_duplicates_in_directory(self.test_dir)
        
        all_files = []
        for files in hash_to_files.values():
            all_files.extend(files)
        
        self.assertNotIn(self.txt_file, all_files)
    
    def test_empty_directory(self):
        """Should handle empty directory."""
        empty_dir = Path(tempfile.mkdtemp())
        try:
            hash_to_files = find_duplicates_in_directory(empty_dir)
            self.assertEqual(len(hash_to_files), 0)
        finally:
            shutil.rmtree(empty_dir)


class TestMoveDuplicates(unittest.TestCase):
    """Test moving duplicates to _duplicates directory."""
    
    def setUp(self):
        """Create temporary test directory with duplicates."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create duplicate files
        self.file1 = self.test_dir / 'photo1.jpg'
        self.file2 = self.test_dir / 'photo2.jpg'
        self.file3 = self.test_dir / 'photo3.jpg'
        
        self.file1.write_text('Duplicate content')
        self.file2.write_text('Duplicate content')
        self.file3.write_text('Unique content')
        
        # Create hash mapping
        self.hash_to_files = {
            'hash1': [self.file1, self.file2],  # Duplicates
            'hash2': [self.file3]  # Unique
        }
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_creates_duplicates_dir(self):
        """Should create _duplicates directory."""
        move_duplicates(self.hash_to_files, self.test_dir)
        duplicates_dir = self.test_dir / '_duplicates'
        self.assertTrue(duplicates_dir.exists())
        self.assertTrue(duplicates_dir.is_dir())
    
    def test_moves_duplicates(self):
        """Should move duplicate files to _duplicates."""
        move_duplicates(self.hash_to_files, self.test_dir)
        
        duplicates_dir = self.test_dir / '_duplicates'
        
        # One of the duplicates should be moved
        moved_files = list(duplicates_dir.iterdir())
        self.assertEqual(len(moved_files), 1)
        
        # Original should still exist
        self.assertTrue(self.file1.exists())
    
    def test_returns_move_count(self):
        """Should return number of files moved."""
        count = move_duplicates(self.hash_to_files, self.test_dir)
        self.assertEqual(count, 1)
    
    def test_no_duplicates(self):
        """Should not create _duplicates if no duplicates."""
        no_dups = {'hash1': [self.file1]}
        count = move_duplicates(no_dups, self.test_dir)
        
        self.assertEqual(count, 0)
        self.assertFalse((self.test_dir / '_duplicates').exists())


class TestRemoveDuplicatesDirectory(unittest.TestCase):
    """Test removing _duplicates directories."""
    
    def setUp(self):
        """Create temporary test directory with _duplicates."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create _duplicates directory with files
        self.duplicates_dir = self.test_dir / '_duplicates'
        self.duplicates_dir.mkdir()
        
        self.dup_file1 = self.duplicates_dir / 'dup1.jpg'
        self.dup_file2 = self.duplicates_dir / 'dup2.jpg'
        self.dup_file3 = self.duplicates_dir / 'dup3.jpg'
        
        self.dup_file1.write_text('Duplicate 1')
        self.dup_file2.write_text('Duplicate 2')
        self.dup_file3.write_text('Duplicate 3')
        
        # Create a nested subdirectory in _duplicates
        self.nested_dir = self.duplicates_dir / 'nested'
        self.nested_dir.mkdir()
        self.nested_file = self.nested_dir / 'nested_dup.jpg'
        self.nested_file.write_text('Nested duplicate')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_removes_duplicates_dir(self):
        """Should remove _duplicates directory."""
        count = remove_duplicates_directory(self.test_dir)
        
        self.assertFalse(self.duplicates_dir.exists())
    
    def test_returns_file_count(self):
        """Should return number of files deleted."""
        count = remove_duplicates_directory(self.test_dir)
        
        # 3 files in root + 1 in nested = 4 total
        self.assertEqual(count, 4)
    
    def test_no_duplicates_dir(self):
        """Should return 0 if _duplicates doesn't exist."""
        # Remove the _duplicates directory first
        shutil.rmtree(self.duplicates_dir)
        
        count = remove_duplicates_directory(self.test_dir)
        self.assertEqual(count, 0)
    
    def test_removes_nested_files(self):
        """Should remove files in nested subdirectories."""
        remove_duplicates_directory(self.test_dir)
        
        self.assertFalse(self.duplicates_dir.exists())
        self.assertFalse(self.nested_dir.exists())
        self.assertFalse(self.nested_file.exists())


class TestDeleteDuplicatesDirectories(unittest.TestCase):
    """Test deleting _duplicates directories in various modes."""
    
    def setUp(self):
        """Create temporary test directory structure with _duplicates."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create _duplicates at root level
        self.root_dups = self.test_dir / '_duplicates'
        self.root_dups.mkdir()
        (self.root_dups / 'root_dup1.jpg').write_text('Root dup 1')
        (self.root_dups / 'root_dup2.jpg').write_text('Root dup 2')
        
        # Create subdirectory with _duplicates
        self.subdir = self.test_dir / 'subdir'
        self.subdir.mkdir()
        self.sub_dups = self.subdir / '_duplicates'
        self.sub_dups.mkdir()
        (self.sub_dups / 'sub_dup1.jpg').write_text('Sub dup 1')
        
        # Create nested subdirectory with _duplicates
        self.nested_subdir = self.subdir / 'nested'
        self.nested_subdir.mkdir()
        self.nested_dups = self.nested_subdir / '_duplicates'
        self.nested_dups.mkdir()
        (self.nested_dups / 'nested_dup1.jpg').write_text('Nested dup 1')
        (self.nested_dups / 'nested_dup2.jpg').write_text('Nested dup 2')
        (self.nested_dups / 'nested_dup3.jpg').write_text('Nested dup 3')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_non_recursive_top_level_only(self):
        """Non-recursive should only remove top-level _duplicates."""
        count = delete_duplicates_directories(self.test_dir, recursive=False)
        
        # Should only remove root _duplicates (2 files)
        self.assertEqual(count, 2)
        self.assertFalse(self.root_dups.exists())
        
        # Subdirectory _duplicates should remain
        self.assertTrue(self.sub_dups.exists())
        self.assertTrue(self.nested_dups.exists())
    
    def test_recursive_removes_all(self):
        """Recursive should remove all _duplicates directories."""
        count = delete_duplicates_directories(self.test_dir, recursive=True)
        
        # Should remove all _duplicates (2 + 1 + 3 = 6 files)
        self.assertEqual(count, 6)
        self.assertFalse(self.root_dups.exists())
        self.assertFalse(self.sub_dups.exists())
        self.assertFalse(self.nested_dups.exists())
    
    def test_recursive_preserves_other_dirs(self):
        """Recursive should preserve regular directories."""
        delete_duplicates_directories(self.test_dir, recursive=True)
        
        # Regular directories should remain
        self.assertTrue(self.subdir.exists())
        self.assertTrue(self.nested_subdir.exists())
    
    def test_no_duplicates_directories(self):
        """Should return 0 if no _duplicates exist."""
        # Remove all _duplicates first
        shutil.rmtree(self.root_dups)
        shutil.rmtree(self.sub_dups)
        shutil.rmtree(self.nested_dups)
        
        count = delete_duplicates_directories(self.test_dir, recursive=True)
        self.assertEqual(count, 0)


class TestScanDirectory(unittest.TestCase):
    """Test directory scanning functionality."""
    
    def setUp(self):
        """Create temporary test directory structure."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create subdirectory
        self.subdir = self.test_dir / 'subdir'
        self.subdir.mkdir()
        
        # Create duplicate files in root
        self.root_file1 = self.test_dir / 'photo1.jpg'
        self.root_file2 = self.test_dir / 'photo2.jpg'
        self.root_file1.write_text('Root duplicate')
        self.root_file2.write_text('Root duplicate')
        
        # Create duplicate files in subdir
        self.sub_file1 = self.subdir / 'photo3.jpg'
        self.sub_file2 = self.subdir / 'photo4.jpg'
        self.sub_file1.write_text('Subdir duplicate')
        self.sub_file2.write_text('Subdir duplicate')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_non_recursive(self):
        """Non-recursive should only scan root directory."""
        count = scan_directory(self.test_dir, recursive=False)
        
        # Should only find duplicates in root
        self.assertEqual(count, 1)
        
        # Subdir duplicates should remain
        self.assertTrue(self.sub_file1.exists())
        self.assertTrue(self.sub_file2.exists())
    
    def test_recursive(self):
        """Recursive should scan all directories."""
        count = scan_directory(self.test_dir, recursive=True)
        
        # Should find duplicates in both directories
        self.assertEqual(count, 2)
    
    def test_excludes_duplicates_dir(self):
        """Should exclude _duplicates directories in recursive mode."""
        # Create a _duplicates directory with files
        dups_dir = self.test_dir / '_duplicates'
        dups_dir.mkdir()
        dup_file = dups_dir / 'already_dup.jpg'
        dup_file.write_text('Already in duplicates')
        
        # Run recursive scan
        count = scan_directory(self.test_dir, recursive=True)
        
        # Should not process files in _duplicates
        self.assertTrue(dup_file.exists())


class TestMediaExtensions(unittest.TestCase):
    """Test media extension constants."""
    
    def test_has_common_extensions(self):
        """Should include common photo and video extensions."""
        expected = {'.jpg', '.jpeg', '.png', '.mp4', '.mov', '.avi'}
        self.assertTrue(expected.issubset(MEDIA_EXTENSIONS))
    
    def test_all_lowercase(self):
        """All extensions should be lowercase."""
        for ext in MEDIA_EXTENSIONS:
            self.assertEqual(ext, ext.lower())


class TestIntegration(unittest.TestCase):
    """Integration tests for complete workflows."""
    
    def setUp(self):
        """Create temporary test directory structure."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create subdirectory
        self.subdir = self.test_dir / 'subdir'
        self.subdir.mkdir()
        
        # Create duplicate files in root
        self.root_file1 = self.test_dir / 'photo1.jpg'
        self.root_file2 = self.test_dir / 'photo2.jpg'
        self.root_file1.write_text('Root duplicate')
        self.root_file2.write_text('Root duplicate')
        
        # Create duplicate files in subdir
        self.sub_file1 = self.subdir / 'photo3.jpg'
        self.sub_file2 = self.subdir / 'photo4.jpg'
        self.sub_file1.write_text('Subdir duplicate')
        self.sub_file2.write_text('Subdir duplicate')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_scan_then_delete(self):
        """Should be able to scan for duplicates then delete _duplicates."""
        # First, scan and create _duplicates
        scan_count = scan_directory(self.test_dir, recursive=True)
        self.assertEqual(scan_count, 2)
        
        # Verify _duplicates were created
        self.assertTrue((self.test_dir / '_duplicates').exists())
        self.assertTrue((self.subdir / '_duplicates').exists())
        
        # Then delete them
        delete_count = delete_duplicates_directories(self.test_dir, recursive=True)
        self.assertGreater(delete_count, 0)
        
        # Verify _duplicates are gone
        self.assertFalse((self.test_dir / '_duplicates').exists())
        self.assertFalse((self.subdir / '_duplicates').exists())
    
    def test_full_workflow(self):
        """Test complete workflow: create duplicates, scan, delete."""
        # Scan for duplicates
        scan_directory(self.test_dir, recursive=True)
        
        # Delete the _duplicates
        delete_duplicates_directories(self.test_dir, recursive=True)
        
        # Scan again - should find same duplicates (they're back in place)
        # Actually, they were moved then deleted, so we need to recreate
        # This test verifies the cycle works
        self.assertTrue(self.root_file1.exists())  # Original should still exist


if __name__ == '__main__':
    unittest.main()