#!/usr/bin/env python3
"""
Test suite for copy.py utility

Tests smart copy functionality with recursive support and _duplicates handling.
"""

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from photo_copy import (
    get_existing_files,
    copy_files_in_directory,
    copy_recursive,
    copy_smart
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


class TestCopyFilesInDirectory(unittest.TestCase):
    """Test copying files in a single directory (non-recursive)."""
    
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
        copied, skipped, failed = copy_files_in_directory(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 2)
        self.assertTrue((self.target_dir / 'new_file1.txt').exists())
        self.assertTrue((self.target_dir / 'new_file2.txt').exists())
    
    def test_skips_existing_files(self):
        """Should skip files that already exist in target."""
        copied, skipped, failed = copy_files_in_directory(self.source_dir, self.target_dir)
        
        self.assertEqual(skipped, 1)
        # Verify the existing file wasn't modified
        self.assertEqual(
            (self.target_dir / 'existing_file.txt').read_text(),
            'Existing content'
        )
    
    def test_returns_correct_counts(self):
        """Should return accurate counts of copied, skipped, and failed."""
        copied, skipped, failed = copy_files_in_directory(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 2)
        self.assertEqual(skipped, 1)
        self.assertEqual(failed, 0)
    
    def test_preserves_metadata(self):
        """Should preserve file metadata (using copy2)."""
        import time
        
        # Set specific modification time
        test_time = time.time() - 86400  # 1 day ago
        os.utime(self.src_file1, (test_time, test_time))
        
        copy_files_in_directory(self.source_dir, self.target_dir)
        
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
        
        copied, skipped, failed = copy_files_in_directory(self.source_dir, self.target_dir)
        
        # Should only copy files, not directories
        self.assertEqual(copied, 3)
        self.assertFalse((self.target_dir / 'subdir').is_dir())


class TestCopyRecursive(unittest.TestCase):
    """Test recursive copy functionality."""
    
    def setUp(self):
        """Create temporary source and target directories with subdirectories."""
        self.temp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.temp_dir) / 'source'
        self.target_dir = Path(self.temp_dir) / 'target'
        
        self.source_dir.mkdir()
        
        # Create subdirectory structure
        self.subdir1 = self.source_dir / 'subdir1'
        self.subdir2 = self.source_dir / 'subdir2'
        self.subdir1.mkdir()
        self.subdir2.mkdir()
        
        # Create nested subdirectory
        self.nested_subdir = self.subdir1 / 'nested'
        self.nested_subdir.mkdir()
        
        # Create files at various levels
        self.root_file = self.source_dir / 'root_file.txt'
        self.sub1_file = self.subdir1 / 'sub1_file.txt'
        self.sub2_file = self.subdir2 / 'sub2_file.txt'
        self.nested_file = self.nested_subdir / 'nested_file.txt'
        
        self.root_file.write_text('Root content')
        self.sub1_file.write_text('Subdir1 content')
        self.sub2_file.write_text('Subdir2 content')
        self.nested_file.write_text('Nested content')
        
        # Create a _duplicates directory that should be ignored
        self.dups_dir = self.source_dir / '_duplicates'
        self.dups_dir.mkdir()
        self.dup_file = self.dups_dir / 'duplicate.jpg'
        self.dup_file.write_text('Duplicate content')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_creates_directory_structure(self):
        """Should create matching directory structure in target."""
        copy_recursive(self.source_dir, self.target_dir)
        
        self.assertTrue((self.target_dir / 'subdir1').exists())
        self.assertTrue((self.target_dir / 'subdir2').exists())
        self.assertTrue((self.target_dir / 'subdir1' / 'nested').exists())
    
    def test_copies_all_files(self):
        """Should copy files from all subdirectories."""
        copied, skipped, failed = copy_recursive(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 4)
        self.assertTrue((self.target_dir / 'root_file.txt').exists())
        self.assertTrue((self.target_dir / 'subdir1' / 'sub1_file.txt').exists())
        self.assertTrue((self.target_dir / 'subdir2' / 'sub2_file.txt').exists())
        self.assertTrue((self.target_dir / 'subdir1' / 'nested' / 'nested_file.txt').exists())
    
    def test_excludes_duplicates_dir(self):
        """Should ignore _duplicates directories."""
        copy_recursive(self.source_dir, self.target_dir)
        
        # _duplicates should not be created in target
        self.assertFalse((self.target_dir / '_duplicates').exists())
        
        # The duplicate file should not be copied
        dup_files = list(self.target_dir.rglob('duplicate.jpg'))
        self.assertEqual(len(dup_files), 0)
    
    def test_skips_existing_files_recursive(self):
        """Should skip files that already exist in recursive mode."""
        # Pre-create one file in target
        target_subdir = self.target_dir / 'subdir1'
        target_subdir.mkdir(parents=True)
        existing_file = target_subdir / 'sub1_file.txt'
        existing_file.write_text('Pre-existing content')
        
        copied, skipped, failed = copy_recursive(self.source_dir, self.target_dir)
        
        # Should skip the existing file
        self.assertEqual(skipped, 1)
        self.assertEqual(copied, 3)
        
        # Existing file should be unchanged
        self.assertEqual(existing_file.read_text(), 'Pre-existing content')
    
    def test_returns_correct_counts(self):
        """Should return accurate counts in recursive mode."""
        copied, skipped, failed = copy_recursive(self.source_dir, self.target_dir)
        
        self.assertEqual(copied, 4)
        self.assertEqual(skipped, 0)
        self.assertEqual(failed, 0)


class TestCopySmart(unittest.TestCase):
    """Test the smart copy wrapper function."""
    
    def setUp(self):
        """Create temporary source and target directories."""
        self.temp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.temp_dir) / 'source'
        self.target_dir = Path(self.temp_dir) / 'target'
        
        self.source_dir.mkdir()
        self.target_dir.mkdir()
        
        # Create test files
        self.file1 = self.source_dir / 'file1.txt'
        self.file2 = self.source_dir / 'file2.txt'
        self.file1.write_text('Content 1')
        self.file2.write_text('Content 2')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_non_recursive_mode(self):
        """Should use non-recursive mode when recursive=False."""
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=False)
        
        self.assertEqual(copied, 2)
    
    def test_recursive_mode(self):
        """Should use recursive mode when recursive=True."""
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=True)
        
        self.assertEqual(copied, 2)


class TestCopyWithDuplicatesDirectory(unittest.TestCase):
    """Test handling of _duplicates directories in various scenarios."""
    
    def setUp(self):
        """Create test structure with _duplicates directories."""
        self.temp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.temp_dir) / 'source'
        self.target_dir = Path(self.temp_dir) / 'target'
        
        self.source_dir.mkdir()
        
        # Create _duplicates at root level
        self.root_dups = self.source_dir / '_duplicates'
        self.root_dups.mkdir()
        (self.root_dups / 'dup1.jpg').write_text('Duplicate 1')
        
        # Create subdirectory with _duplicates
        self.subdir = self.source_dir / 'photos'
        self.subdir.mkdir()
        self.sub_dups = self.subdir / '_duplicates'
        self.sub_dups.mkdir()
        (self.sub_dups / 'dup2.jpg').write_text('Duplicate 2')
        
        # Create regular files
        (self.source_dir / 'normal.jpg').write_text('Normal file')
        (self.subdir / 'normal2.jpg').write_text('Normal file 2')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_ignores_all_duplicates_dirs(self):
        """Should ignore _duplicates at all levels."""
        copied, skipped, failed = copy_recursive(self.source_dir, self.target_dir)
        
        # Should only copy normal files
        self.assertEqual(copied, 2)
        
        # No _duplicates directories should exist in target
        all_dups = list(self.target_dir.rglob('_duplicates'))
        self.assertEqual(len(all_dups), 0)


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
        
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=False)
        
        self.assertEqual(copied, 1)
        self.assertEqual(failed, 0)
        self.assertTrue((self.target_dir / 'photo with spaces.jpg').exists())
    
    def test_unicode_characters(self):
        """Should handle unicode characters in filenames."""
        unicode_file = self.source_dir / '照片_001.jpg'
        unicode_file.write_text('Content')
        
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=False)
        
        self.assertEqual(copied, 1)
        self.assertEqual(failed, 0)
        self.assertTrue((self.target_dir / '照片_001.jpg').exists())
    
    def test_special_characters_recursive(self):
        """Should handle special characters in recursive mode."""
        subdir = self.source_dir / 'subdir'
        subdir.mkdir()
        
        special_file = subdir / 'фото_2024.jpg'
        special_file.write_text('Content')
        
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=True)
        
        self.assertEqual(copied, 1)
        self.assertEqual(failed, 0)
        self.assertTrue((self.target_dir / 'subdir' / 'фото_2024.jpg').exists())


class TestCopyEdgeCases(unittest.TestCase):
    """Test edge cases and error handling."""
    
    def setUp(self):
        """Create temporary directories."""
        self.temp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.temp_dir) / 'source'
        self.target_dir = Path(self.temp_dir) / 'target'
        
        self.source_dir.mkdir()
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_empty_source_directory(self):
        """Should handle empty source directory."""
        self.target_dir.mkdir()
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=False)
        
        self.assertEqual(copied, 0)
        self.assertEqual(skipped, 0)
        self.assertEqual(failed, 0)
    
    def test_empty_source_recursive(self):
        """Should handle empty source directory in recursive mode."""
        self.target_dir.mkdir()
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=True)
        
        self.assertEqual(copied, 0)
        self.assertEqual(skipped, 0)
        self.assertEqual(failed, 0)
    
    def test_deeply_nested_structure(self):
        """Should handle deeply nested directory structures."""
        # Create deep nesting
        current = self.source_dir
        depth = 10
        for i in range(depth):
            current = current / f'level{i}'
            current.mkdir()
            (current / f'file{i}.txt').write_text(f'Content {i}')
        
        self.target_dir.mkdir()
        copied, skipped, failed = copy_smart(self.source_dir, self.target_dir, recursive=True)
        
        self.assertEqual(copied, depth)
        self.assertEqual(failed, 0)
        
        # Verify deepest file exists
        deepest = self.target_dir
        for i in range(depth):
            deepest = deepest / f'level{i}'
        self.assertTrue((deepest / f'file{depth-1}.txt').exists())


if __name__ == '__main__':
    unittest.main()