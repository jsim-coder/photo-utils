You are my coding companion

I want you to write some python utilities to manage my photos and videos.

Structure the subdirectories like a coding project. e.g python files in the src directory 

All commandline utils will have a -h swich which will show command line usage help

Write test code for theses utils.

Util 1 - photo_dedup.py 
This is command line utility that iterates a directory structure and find duplicate photos.  
    dedup.py [-r] [-d] [-h] [target_dir]

Command lines
-r switch at the command line will iterate the directory tree.  No switch will just do the directory specificied or the current directory if no specification.
-d deletes the _duplicates directory and its contents.  It works with the -r switch where -d and -r recursed and removes all _duplicates directories.  Without -r the utility will only remove the _duplicates ddirectory found at the top level of the target directory.


For each directory create a _duplicates directory and move the duplicates into this directory.  
Make sure the _duplicates directory is excluded from scanning when a -r switch is specified.


Util 2 - photo_copy.py 
This is command line utility that only copies files into the new directory that don't already exist.
    copy.py [-r]  [-h]  source_dir target_dir 

The copy.py utility will work on the stated directories and if speficied with the -r switch will iterate to all subdirectories.  If it encounters a _duplicates directory it will ignore this directory.  If the target directory doesn't any source directories, create them copy the unique files.



Util 3 - photo_date_prepend.py 
This is command line utility that prepends the date the photo was taken
    copy.py [-r]  [-h] [target_dir]

The date_prepend.py utility will work on the stated directories and if speficied with the -r switch will iterate to all subdirectories.  It reads the date taken from the image properties and prepends the file name with the date yyyymmdd_
    
Use cases   
If the image has no date properties - skip the file and don't change the name
If the image has date properties such as date taken, create or date modified and already has a "date like" name starting with yyyymmdd - replace this with the oldest file date found in the format yyyymmdd_
If the image has date properties such as date taken, create or date modified no date "date like" name starting with yyyymmdd - prepend prepend the filename with the oldest file date found in the format yyyymmdd_



