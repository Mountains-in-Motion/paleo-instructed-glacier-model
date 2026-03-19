#!/usr/bin/env python3
"""
Script to merge shapefiles within a specified range from a single folder.
Merges files from start_file to end_file (e.g., ICE03500.shp to ICE02000.shp).
"""

import os
import sys
import argparse
from pathlib import Path
import geopandas as gpd
import pandas as pd
import re

def extract_numeric_part(filename):
    """Extract numeric part from filename for sorting."""
    match = re.search(r'(\d+)', filename)
    return int(match.group(1)) if match else 0

def get_shapefiles_in_range(folder_path, start_file, end_file):
    """Get shapefiles within the specified range."""
    folder = Path(folder_path)
    if not folder.exists():
        raise ValueError(f"Folder {folder_path} does not exist")
    
    # Get all shapefiles
    all_shapefiles = list(folder.glob("*.shp"))
    
    # Extract numeric parts for comparison
    start_num = extract_numeric_part(start_file)
    end_num = extract_numeric_part(end_file)
    
    # Ensure proper range (start should be higher than end for decreasing sequence)
    if start_num < end_num:
        start_num, end_num = end_num, start_num
    
    # Filter files within range
    files_in_range = []
    for shp_file in all_shapefiles:
        file_num = extract_numeric_part(shp_file.stem)
        if end_num <= file_num <= start_num:
            files_in_range.append(shp_file)
    
    # Sort by numeric value (descending)
    files_in_range.sort(key=lambda x: extract_numeric_part(x.stem), reverse=True)
    
    return files_in_range

def load_shapefile(file_path):
    """Load a shapefile."""
    try:
        return gpd.read_file(file_path)
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return None

def merge_range_shapefiles(input_folder, start_file, end_file, output_file):
    """Merge shapefiles within the specified range."""
    print(f"Looking for shapefiles from {start_file} to {end_file} in {input_folder}")
    
    # Get files in range
    try:
        files_to_merge = get_shapefiles_in_range(input_folder, start_file, end_file)
    except ValueError as e:
        print(f"Error: {e}")
        return False
    
    if not files_to_merge:
        print(f"No shapefiles found in the range {start_file} to {end_file}")
        return False
    
    print(f"Found {len(files_to_merge)} shapefiles to merge:")
    for file in files_to_merge:
        print(f"  - {file.name}")
    
    # Load all shapefiles
    gdfs_to_merge = []
    for file_path in files_to_merge:
        gdf = load_shapefile(file_path)
        if gdf is not None:
            gdfs_to_merge.append(gdf)
        else:
            print(f"Warning: Skipping {file_path.name} due to loading error")
    
    if not gdfs_to_merge:
        print("Error: No valid shapefiles could be loaded")
        return False
    
    print(f"Successfully loaded {len(gdfs_to_merge)} shapefiles")
    
    if len(gdfs_to_merge) == 1:
        print("Only one shapefile loaded, copying as-is")
        merged_gdf = gdfs_to_merge[0]
    else:
        print(f"Merging {len(gdfs_to_merge)} shapefiles...")
        # Concatenate all geometries
        merged_gdf = gpd.GeoDataFrame(pd.concat(gdfs_to_merge, ignore_index=True))
        
        # Create union of all geometries
        union_geometry = merged_gdf.geometry.union_all()
        
        # Create new GeoDataFrame with the union
        merged_gdf = gpd.GeoDataFrame(
            {'geometry': [union_geometry]}, 
            crs=gdfs_to_merge[0].crs
        )
    
    # Save the merged shapefile
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    merged_gdf.to_file(output_path)
    print(f"Saved merged shapefile: {output_path}")
    return True

def main():
    parser = argparse.ArgumentParser(
        description="Merge shapefiles within a specified range from a single folder"
    )
    parser.add_argument(
        "input_folder", 
        help="Input folder path containing shapefiles"
    )
    parser.add_argument(
        "--start", 
        required=True,
        help="Starting file name (e.g., ICE03500)"
    )
    parser.add_argument(
        "--end", 
        required=True,
        help="Ending file name (e.g., ICE02000)"
    )
    parser.add_argument(
        "--output", 
        default="local_lgm_maxima_merge.shp",
        help="Output shapefile name (default: local_lgm_maxima_merge.shp)"
    )
    
    args = parser.parse_args()
    
    # Validate input folder
    input_folder = Path(args.input_folder).expanduser()
    if not input_folder.exists() or not input_folder.is_dir():
        print(f"Error: Invalid input folder: {args.input_folder}")
        sys.exit(1)
    
    print(f"Input folder: {input_folder}")
    print(f"Range: {args.start} to {args.end}")
    print(f"Output file: {args.output}")
    
    success = merge_range_shapefiles(
        str(input_folder), 
        args.start, 
        args.end, 
        args.output
    )
    
    if success:
        print("Merging complete!")
    else:
        print("Merging failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()