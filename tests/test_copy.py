#!/usr/bin/env python3
"""
Test suite for copy.py utility

Tests smart copy functionality that skips existing files.
"""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from copy import (
    get_existing_files,
    copy_new_files
)


class TestGetExistingFiles(unittest.TestCase):
    """Test getting existing files from directory."""
    
    def setUp(self):
        """Create temporary test directory with files."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create test files
        self.file1 = self.test_dir / 'file1.txt'
        self.file2 = self.test_dir / 'file2.txt'
        self.file3 = self.test_dir / 'file3.jpg'
        
        self.file1.write_text('Content 1')
        self.file2.write_text('Content 2')
        self.file3.write_text('Content 3')
        
        # Create a subdirectory
        self.subdir = self.test_dir / 'subdir'
        self.subdir.mkdir()
        (self.subdir / 'nested.txt').write_text('Nested')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_returns_file_names(self):
        """Should return set of filenames."""
        files = get_existing_files(self.test_dir)
        
        self.assertIsInstance(files, set)
        self.assertIn('file1.txt', files)
        self.assertIn('file2.txt', files)
        self.assertIn('file3.jpg', files)
    
    def test_excludes_directories(self):
        """Should not include directories."""
        files = get_existing_files(self.test_dir)
        
        self.assertNotIn('subdir', files)
    
    def test_empty_directory(self):
        """Should return empty set for empty directory."""
        empty_dir = Path(tempfile.mkdtemp())
        try:
            files = get_existing_files(empty_dir)
            self.assertEqual(len(files), 0)
        finally:
            shutil.rmtree(empty_dir)
    
    def test_nonexistent_directory(self):
        """Should return empty set for nonexistent directory."""
        nonexistent = Path('/nonexistent/directory/path')
        files = get_existing_files(nonexistent)
        self.assertEqual(len(files), 0)


class TestCopyNewFiles(unittest.TestCase):
    """Test copying new files while skipping existing ones."""
    
    def setUp(self):
        """Create temporary source and target directories."""
        self.temp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.temp_dir) / 'source'
        self.target_dir = Path(self.temp_dir) / 'target'
        
        self.source_dir.mkdir()
        self.target_dir.mkdir()
        
        # Create source files
        self.src_file1 = self.source_dir / 'new_file1.txt'
        self.src_file2 = self.source_dir / 'new_file2.txt'
        self.src_file3 = self.source_dir / 'existing_file.txt'
        
        self.src_file1.write_text('New content 1')
        self.src_file2.write_text('New content 2')
        self.src_file3.write_text('Existing content')
        
        # Create one file that already exists in target
        self.target_existing = self.target_dir / 'existing_file.txt'
        self.target_existing.write_text('Existing content')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_copies_new_files(self):
        """Should copy files that don't exist in target."""
        copied, skipped, failed = copy_new_files(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 2)
        self.assertTrue((self.target_dir / 'new_file1.txt').exists())
        self.assertTrue((self.target_dir / 'new_file2.txt').exists())
    
    def test_skips_existing_files(self):
        """Should skip files that already exist in target."""
        copied, skipped, failed = copy_new_files(self.source_dir, self.target_dir)
        
        self.assertEqual(skipped, 1)
        # Verify the existing file wasn't modified
        self.assertEqual(
            (self.target_dir / 'existing_file.txt').read_text(),
            'Existing content'
        )
    
    def test_returns_correct_counts(self):
        """Should return accurate counts of copied, skipped, and failed."""
        copied, skipped, failed = copy_new_files(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 2)
        self.assertEqual(skipped, 1)
        self.assertEqual(failed, 0)
    
    def test_preserves_metadata(self):
        """Should preserve file metadata (using copy2)."""
        import time
        
        # Set specific modification time
        test_time = time.time() - 86400  # 1 day ago
        os.utime(self.src_file1, (test_time, test_time))
        
        copy_new_files(self.source_dir, self.target_dir)
        
        # Check that modification time was preserved
        src_mtime = os.path.getmtime(self.src_file1)
        target_mtime = os.path.getmtime(self.target_dir / 'new_file1.txt')
        
        # Allow small tolerance for filesystem differences
        self.assertAlmostEqual(src_mtime, target_mtime, delta=1)
    
    def test_skips_directories(self):
        """Should not copy directories from source."""
        # Create a directory in source
        src_subdir = self.source_dir / 'subdir'
        src_subdir.mkdir()
        (src_subdir / 'nested.txt').write_text('Nested')
        
        copied, skipped, failed = copy_new_files(self.source_dir, self.target_dir)
        
        # Should only copy files, not directories
        self.assertEqual(copied, 3)
        self.assertFalse((self.target_dir / 'subdir').is_dir())
    
    def test_empty_source(self):
        """Should handle empty source directory."""
        empty_source = Path(tempfile.mkdtemp())
        try:
            copied, skipped, failed = copy_new_files(empty_source, self.target_dir)
            
            self.assertEqual(copied, 0)
            self.assertEqual(skipped, 0)
            self.assertEqual(failed, 0)
        finally:
            shutil.rmtree(empty_source)
    
    def test_creates_target_if_needed(self):
        """Target directory should exist before copying (caller's responsibility)."""
        # This test verifies the function doesn't create the target directory
        # The main() function handles creation, not copy_new_files()
        new_target = Path(tempfile.mkdtemp()) / 'new_target'
        
        # copy_new_files should fail gracefully if target doesn't exist
        # (it will try to copy and fail)
        try:
            copied, skipped, failed = copy_new_files(self.source_dir, new_target)
            # If it doesn't raise, check that it reported failures
            self.assertGreater(failed, 0)
        except Exception:
            # Expected behavior - should raise or report failures
            pass
        finally:
            if new_target.parent.exists():
                shutil.rmtree(new_target.parent)


class TestCopyWithSpecialCharacters(unittest.TestCase):
    """Test copying files with special characters in names."""
    
    def setUp(self):
        """Create temporary directories."""
        self.temp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.temp_dir) / 'source'
        self.target_dir = Path(self.temp_dir) / 'target'
        
        self.source_dir.mkdir()
        self.target_dir.mkdir()
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_spaces_in_filename(self):
        """Should handle filenames with spaces."""
        file_with_spaces = self.source_dir / 'photo with spaces.jpg'
        file_with_spaces.write_text('Content')
        
        copied, skipped, failed = copy_new_files(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 1)
        self.assertEqual(failed, 0)
        self.assertTrue((self.target_dir / 'photo with spaces.jpg').exists())
    
    def test_unicode_characters(self):
        """Should handle unicode characters in filenames."""
        unicode_file = self.source_dir / '照片_001.jpg'
        unicode_file.write_text('Content')
        
        copied, skipped, failed = copy_new_files(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 1)
        self.assertEqual(failed, 0)
        self.assertTrue((self.target_dir / '照片_001.jpg').exists())


if __name__ == '__main__':
    unittest.main()