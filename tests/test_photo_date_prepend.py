#!/usr/bin/env python3
"""
Test suite for photo_date_prepend.py utility

Tests date extraction from EXIF and filename manipulation.
Only tests EXIF-based date extraction (no file modification time fallback).
"""

import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from photo_date_prepend import (
    is_media_file,
    get_exif_date,
    extract_existing_date,
    format_date_for_filename,
    prepend_date_to_file,
    process_directory,
    MEDIA_EXTENSIONS,
    DATE_PATTERN
)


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


class TestExtractExistingDate(unittest.TestCase):
    """Test extracting existing date from filenames."""
    
    def test_valid_date_prefix(self):
        """Should extract valid YYYYMMDD prefix."""
        test_cases = [
            ('20231225_photo.jpg', '20231225'),
            ('20240101_image.png', '20240101'),
            ('20231231_video.mp4', '20231231'),
        ]
        
        for filename, expected in test_cases:
            with self.subTest(filename=filename):
                result = extract_existing_date(filename)
                self.assertEqual(result, expected)
    
    def test_no_date_prefix(self):
        """Should return None for filenames without date prefix."""
        test_cases = [
            'photo.jpg',
            'IMG_1234.jpg',
            'vacation_2023.png',
            '2023-12-25_photo.jpg',  # Wrong format (has dashes)
            '231225_photo.jpg',  # Wrong format (6 digits)
            '202312250_photo.jpg',  # Wrong format (9 digits)
        ]
        
        for filename in test_cases:
            with self.subTest(filename=filename):
                result = extract_existing_date(filename)
                self.assertIsNone(result)
    
    def test_date_pattern_regex(self):
        """Test the date pattern regex directly."""
        # Valid matches
        self.assertIsNotNone(DATE_PATTERN.match('20231225_photo.jpg'))
        self.assertIsNotNone(DATE_PATTERN.match('20240101_image.png'))
        
        # Invalid matches
        self.assertIsNone(DATE_PATTERN.match('photo_20231225.jpg'))
        self.assertIsNone(DATE_PATTERN.match('2023-12-25_photo.jpg'))


class TestFormatDateForFilename(unittest.TestCase):
    """Test date formatting for filenames."""
    
    def test_format_datetime(self):
        """Should format datetime as YYYYMMDD."""
        test_cases = [
            (datetime(2023, 12, 25), '20231225'),
            (datetime(2024, 1, 1), '20240101'),
            (datetime(2023, 6, 15, 14, 30, 45), '20230615'),
        ]
        
        for dt, expected in test_cases:
            with self.subTest(datetime=dt):
                result = format_date_for_filename(dt)
                self.assertEqual(result, expected)


class TestPrependDateToFile(unittest.TestCase):
    """Test prepending date to filenames."""
    
    def setUp(self):
        """Create temporary test directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    @patch('photo_date_prepend.get_exif_date')
    def test_prepend_date_no_existing(self, mock_get_date):
        """Should prepend date to filename without existing date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file
        test_file = self.test_dir / 'photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        self.assertTrue((self.test_dir / '20231225_photo.jpg').exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_skip_correct_date(self, mock_get_date):
        """Should skip file with correct existing date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file with correct date prefix
        test_file = self.test_dir / '20231225_photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertFalse(success)
        self.assertIn('Skipped', message)
        self.assertTrue(test_file.exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_replace_incorrect_date(self, mock_get_date):
        """Should replace incorrect existing date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file with wrong date prefix
        test_file = self.test_dir / '20240101_photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        self.assertTrue((self.test_dir / '20231225_photo.jpg').exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_skip_no_exif_date(self, mock_get_date):
        """Should skip file without EXIF date information."""
        mock_get_date.return_value = None
        
        # Create test file
        test_file = self.test_dir / 'photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertFalse(success)
        self.assertIn('Skipped', message)
        self.assertIn('no EXIF date', message)
        self.assertTrue(test_file.exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_dry_run(self, mock_get_date):
        """Should not rename in dry run mode."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file
        test_file = self.test_dir / 'photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file, dry_run=True)
        
        self.assertTrue(success)
        self.assertTrue(test_file.exists())
        self.assertIn('Would rename', message)


class TestProcessDirectory(unittest.TestCase):
    """Test directory processing."""
    
    def setUp(self):
        """Create temporary test directory structure."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
        
        # Create subdirectory
        self.subdir = self.test_dir / 'subdir'
        self.subdir.mkdir()
        
        # Create test files
        self.file1 = self.test_dir / 'photo1.jpg'
        self.file2 = self.test_dir / 'photo2.jpg'
        self.file3 = self.subdir / 'photo3.jpg'
        
        self.file1.write_text('content 1')
        self.file2.write_text('content 2')
        self.file3.write_text('content 3')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    @patch('photo_date_prepend.get_exif_date')
    def test_non_recursive(self, mock_get_date):
        """Should only process files in top directory (non-recursive)."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # Should only process files in root (2 files)
        self.assertEqual(renamed, 2)
        # Subdir file should remain unchanged
        self.assertTrue(self.file3.exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_recursive(self, mock_get_date):
        """Should process files in all subdirectories."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=True)
        
        # Should process all 3 files
        self.assertEqual(renamed, 3)
    
    @patch('photo_date_prepend.get_exif_date')
    def test_skip_non_media(self, mock_get_date):
        """Should skip non-media files."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create non-media file
        txt_file = self.test_dir / 'readme.txt'
        txt_file.write_text('text content')
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # Should only process media files (2)
        self.assertEqual(renamed, 2)
        # Text file should remain unchanged
        self.assertTrue(txt_file.exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_count_skipped_no_exif(self, mock_get_date):
        """Should count files without EXIF as skipped."""
        mock_get_date.return_value = None
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # All files should be skipped (no EXIF)
        self.assertEqual(renamed, 0)
        self.assertEqual(skipped, 2)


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


class TestEdgeCases(unittest.TestCase):
    """Test edge cases and special scenarios."""
    
    def setUp(self):
        """Create temporary test directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    @patch('photo_date_prepend.get_exif_date')
    def test_target_exists(self, mock_get_date):
        """Should skip if target filename already exists."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create two files that would have same target name
        file1 = self.test_dir / 'photo1.jpg'
        file2 = self.test_dir / 'photo2.jpg'
        
        file1.write_text('content 1')
        file2.write_text('content 2')
        
        # Process first file
        success1, _ = prepend_date_to_file(file1)
        self.assertTrue(success1)
        
        # Process second file - should skip because target exists
        success2, message = prepend_date_to_file(file2)
        self.assertFalse(success2)
        self.assertIn('target exists', message)
    
    @patch('photo_date_prepend.get_exif_date')
    def test_complex_filename(self, mock_get_date):
        """Should handle complex filenames with multiple underscores."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create file with complex name
        test_file = self.test_dir / 'IMG_2023_12_25_vacation_photo.jpg'
        test_file.write_text('content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        # Should preserve the rest of the filename
        expected = self.test_dir / '20231225_IMG_2023_12_25_vacation_photo.jpg'
        self.assertTrue(expected.exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_special_characters_filename(self, mock_get_date):
        """Should handle filenames with special characters."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create file with special characters
        test_file = self.test_dir / 'photo (1).jpg'
        test_file.write_text('content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        expected = self.test_dir / '20231225_photo (1).jpg'
        self.assertTrue(expected.exists())
    
    @patch('photo_date_prepend.get_exif_date')
    def test_mixed_files_with_and_without_exif(self, mock_get_date):
        """Should process files with EXIF and skip those without."""
        # Create files
        file1 = self.test_dir / 'photo1.jpg'
        file2 = self.test_dir / 'photo2.jpg'
        file3 = self.test_dir / 'photo3.jpg'
        
        file1.write_text('content 1')
        file2.write_text('content 2')
        file3.write_text('content 3')
        
        # Mock: file1 and file3 have EXIF, file2 doesn't
        def mock_get_exif_date_side_effect(file_path):
            if file_path.name in ['photo1.jpg', 'photo3.jpg']:
                return datetime(2023, 12, 25)
            return None
        
        mock_get_date.side_effect = mock_get_exif_date_side_effect
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # 2 files renamed (with EXIF), 1 skipped (no EXIF)
        self.assertEqual(renamed, 2)
        self.assertEqual(skipped, 1)


if __name__ == '__main__':
    unittest.main()