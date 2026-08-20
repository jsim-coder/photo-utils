#!/usr/bin/env python3
"""
Test suite for photo_date_prepend.py utility

Tests date extraction from multiple sources (EXIF + file stats) and filename manipulation.
"""

import os
import shutil
import sys
import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch, MagicMock

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from photo_date_prepend import (
    is_media_file,
    get_exif_dates,
    get_file_stat_dates,
    get_oldest_date,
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


class TestGetFileStatDates(unittest.TestCase):
    """Test file stat date extraction."""
    
    def setUp(self):
        """Create temporary test file."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = Path(self.temp_dir) / 'test.jpg'
        self.test_file.write_text('test content')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    def test_gets_mtime(self):
        """Should get file modification time."""
        dates = get_file_stat_dates(self.test_file)
        
        self.assertGreater(len(dates), 0)
        # Should contain modification time
        mtime = datetime.fromtimestamp(os.path.getmtime(self.test_file))
        # Allow 1 second tolerance
        self.assertAlmostEqual(dates[0].timestamp(), mtime.timestamp(), delta=1)


class TestGetOldestDate(unittest.TestCase):
    """Test getting oldest date from multiple sources."""
    
    def setUp(self):
        """Create temporary test file."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = Path(self.temp_dir) / 'test.jpg'
        self.test_file.write_text('test content')
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    @patch('photo_date_prepend.get_exif_dates')
    def test_oldest_from_multiple_sources(self, mock_exif):
        """Should return oldest date from all sources."""
        # Mock EXIF date (newer)
        mock_exif.return_value = [datetime(2024, 1, 1)]
        
        oldest = get_oldest_date(self.test_file)
        
        # Should return file mtime (older than mocked EXIF)
        self.assertIsInstance(oldest, datetime)
        # File mtime should be older than 2024
        self.assertLess(oldest.year, 2024)
    
    @patch('photo_date_prepend.get_exif_dates')
    def test_no_dates(self, mock_exif):
        """Should return None if no dates available."""
        mock_exif.return_value = []
        
        # Mock stat to fail
        with patch.object(Path, 'stat', side_effect=OSError()):
            oldest = get_oldest_date(self.test_file)
            self.assertIsNone(oldest)


class TestPrependDateToFile(unittest.TestCase):
    """Test prepending date to filenames."""
    
    def setUp(self):
        """Create temporary test directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_use_case_1_no_date(self, mock_get_date):
        """Use case 1: No date properties -> Skip file."""
        mock_get_date.return_value = None
        
        # Create test file
        test_file = self.test_dir / 'photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertFalse(success)
        self.assertIn('Skipped', message)
        self.assertIn('no date properties', message)
        self.assertTrue(test_file.exists())
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_use_case_2_replace_existing_date(self, mock_get_date):
        """Use case 2: Has date + existing YYYYMMDD prefix -> Replace with oldest date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file with wrong date prefix
        test_file = self.test_dir / '20240101_photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        self.assertTrue((self.test_dir / '20231225_photo.jpg').exists())
        self.assertIn('Replaced date', message)
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_use_case_3_prepend_no_existing_date(self, mock_get_date):
        """Use case 3: Has date + no YYYYMMDD prefix -> Prepend with oldest date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file without date prefix
        test_file = self.test_dir / 'photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        self.assertTrue((self.test_dir / '20231225_photo.jpg').exists())
        self.assertIn('Prepended date', message)
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_skip_correct_date(self, mock_get_date):
        """Should skip file with correct existing date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file with correct date prefix
        test_file = self.test_dir / '20231225_photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertFalse(success)
        self.assertIn('Skipped', message)
        self.assertIn('date matches', message)
        self.assertTrue(test_file.exists())
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_dry_run(self, mock_get_date):
        """Should not rename in dry run mode."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        # Create test file
        test_file = self.test_dir / 'photo.jpg'
        test_file.write_text('test content')
        
        success, message = prepend_date_to_file(test_file, dry_run=True)
        
        self.assertTrue(success)
        self.assertTrue(test_file.exists())
        self.assertIn('Would', message)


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
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_non_recursive(self, mock_get_date):
        """Should only process files in top directory (non-recursive)."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # Should only process files in root (2 files)
        self.assertEqual(renamed, 2)
        # Subdir file should remain unchanged
        self.assertTrue(self.file3.exists())
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_recursive(self, mock_get_date):
        """Should process files in all subdirectories."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=True)
        
        # Should process all 3 files
        self.assertEqual(renamed, 3)
    
    @patch('photo_date_prepend.get_oldest_date')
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
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_count_skipped_no_date(self, mock_get_date):
        """Should count files without dates as skipped."""
        mock_get_date.return_value = None
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # All files should be skipped (no dates)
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


class TestUseCases(unittest.TestCase):
    """Test the three specific use cases."""
    
    def setUp(self):
        """Create temporary test directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_dir = Path(self.temp_dir)
    
    def tearDown(self):
        """Clean up temporary files."""
        shutil.rmtree(self.temp_dir)
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_use_case_1_skip_no_date(self, mock_get_date):
        """Use case 1: Skip files without any date properties."""
        mock_get_date.return_value = None
        
        test_file = self.test_dir / 'no_date.jpg'
        test_file.write_text('content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertFalse(success)
        self.assertIn('Skipped', message)
        self.assertTrue(test_file.exists())
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_use_case_2_replace_wrong_date(self, mock_get_date):
        """Use case 2: Replace existing date with oldest found date."""
        oldest = datetime(2020, 1, 1)  # Oldest
        mock_get_date.return_value = oldest
        
        test_file = self.test_dir / '20231225_photo.jpg'
        test_file.write_text('content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        # Should use oldest date (2020)
        self.assertTrue((self.test_dir / '20200101_photo.jpg').exists())
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_use_case_3_prepend_fresh(self, mock_get_date):
        """Use case 3: Prepend date to filename without existing date."""
        mock_get_date.return_value = datetime(2023, 12, 25)
        
        test_file = self.test_dir / 'IMG_1234.jpg'
        test_file.write_text('content')
        
        success, message = prepend_date_to_file(test_file)
        
        self.assertTrue(success)
        self.assertFalse(test_file.exists())
        self.assertTrue((self.test_dir / '20231225_IMG_1234.jpg').exists())
    
    @patch('photo_date_prepend.get_oldest_date')
    def test_mixed_use_cases(self, mock_get_date):
        """Test multiple files with different use cases."""
        # Create files for different use cases
        file1 = self.test_dir / 'no_date.jpg'  # Use case 1
        file2 = self.test_dir / '20240101_wrong.jpg'  # Use case 2
        file3 = self.test_dir / 'fresh.jpg'  # Use case 3
        
        file1.write_text('content 1')
        file2.write_text('content 2')
        file3.write_text('content 3')
        
        # Mock: file1 has no date, file2 and file3 have dates
        def mock_get_date_side_effect(file_path):
            if file_path.name == 'no_date.jpg':
                return None
            return datetime(2023, 12, 25)
        
        mock_get_date.side_effect = mock_get_date_side_effect
        
        renamed, skipped, failed = process_directory(self.test_dir, recursive=False)
        
        # file1 skipped (no date), file2 renamed (replace), file3 renamed (prepend)
        self.assertEqual(renamed, 2)
        self.assertEqual(skipped, 1)


if __name__ == '__main__':
    unittest.main()