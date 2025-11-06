#!/usr/bin/env python3
"""
Script to process ESRI shape files by removing the last digit from filenames
and copying them to a destination folder.
"""

import os
import sys
import argparse
import shutil
import glob
from pathlib import Path

# Hardcoded default destination path
DEFAULT_DESTINATION = os.path.expanduser("~/one_drive/Eline Sterre Rentier's files - Sjur- glacier reconstructions/best_fit_validated_mountain_range_results")

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Process ESRI shape files by removing last digit from filenames"
    )
    parser.add_argument(
        "input_path",
        help="Input directory containing ICE*.shp files"
    )
    parser.add_argument(
        "folder_name",
        help="Name of the folder to create in destination path"
    )
    parser.add_argument(
        "destination_path",
        nargs="?",
        default=DEFAULT_DESTINATION,
        help=f"Destination path (default: {DEFAULT_DESTINATION})"
    )
    
    return parser.parse_args()

def find_ice_files(input_path):
    """Find all ICE*.* files in the input directory."""
    ice_files = []
    pattern = os.path.join(input_path, "ICE*.*")
    ice_files = glob.glob(pattern)
    return sorted(ice_files)

def transform_filename(original_filename):
    """Remove the last digit from the filename before the extension."""
    name, ext = os.path.splitext(original_filename)
    
    # Find the base name (ICE part) and the digits
    if name.startswith("ICE") and len(name) > 3:
        # Remove the last digit
        if name[-1].isdigit():
            new_name = name[:-1]
            return new_name + ext
    
    return original_filename

def process_files(input_path, destination_path, folder_name):
    """Process all ICE files and copy them with transformed names."""
    # Create destination folder
    dest_folder = os.path.join(destination_path, folder_name)
    os.makedirs(dest_folder, exist_ok=True)
    
    # Find all ICE files
    ice_files = find_ice_files(input_path)
    
    if not ice_files:
        print(f"No ICE*.* files found in {input_path}")
        return
    
    print(f"Found {len(ice_files)} ICE files to process")
    
    processed_count = 0
    for file_path in ice_files:
        original_filename = os.path.basename(file_path)
        new_filename = transform_filename(original_filename)
        
        dest_file_path = os.path.join(dest_folder, new_filename)
        
        try:
            shutil.copy2(file_path, dest_file_path)
            print(f"Copied: {original_filename} -> {new_filename}")
            processed_count += 1
        except Exception as e:
            print(f"Error copying {original_filename}: {e}")
    
    print(f"Successfully processed {processed_count} files to {dest_folder}")

def main():
    """Main function."""
    args = parse_arguments()
    
    # Expand user path if needed
    input_path = os.path.expanduser(args.input_path)
    destination_path = os.path.expanduser(args.destination_path)
    
    # Validate input path
    if not os.path.isdir(input_path):
        print(f"Error: Input path '{input_path}' is not a valid directory")
        sys.exit(1)
    
    # Validate destination path
    if not os.path.isdir(destination_path):
        print(f"Error: Destination path '{destination_path}' is not a valid directory")
        sys.exit(1)
    
    print(f"Input path: {input_path}")
    print(f"Destination path: {destination_path}")
    print(f"Folder name: {args.folder_name}")
    
    process_files(input_path, destination_path, args.folder_name)

if __name__ == "__main__":
    main()
