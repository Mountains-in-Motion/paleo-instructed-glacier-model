#!/usr/bin/env python3
"""
Script to merge/union shapefiles from multiple input directories.
Takes arbitrary number of input folder paths and creates unions of shapefiles with matching names.
"""

import os
import sys
import argparse
from pathlib import Path
import geopandas as gpd
import pandas as pd
from collections import defaultdict

# Configuration
OUTPUT_DIR = "~/external/merged_median_extents/fixed_bale_and_ahmar_merged_median_extent/"

def get_shapefile_names(folder_path):
    """Extract unique shapefile names from a folder (without extensions)."""
    folder = Path(folder_path)
    if not folder.exists():
        print(f"Warning: Folder {folder_path} does not exist")
        return set()
    
    shapefile_names = set()
    for file in folder.glob("*.shp"):
        shapefile_names.add(file.stem)
    return shapefile_names

def load_shapefile(folder_path, shapefile_name):
    """Load a shapefile from a folder."""
    shp_path = Path(folder_path) / f"{shapefile_name}.shp"
    if shp_path.exists():
        try:
            return gpd.read_file(shp_path)
        except Exception as e:
            print(f"Error loading {shp_path}: {e}")
            return None
    return None

def merge_shapefiles(input_folders, output_dir):
    """Merge shapefiles with matching names from multiple input folders."""
    output_path = Path(output_dir).expanduser()
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Collect all unique shapefile names across all input folders
    all_shapefile_names = set()
    for folder in input_folders:
        names = get_shapefile_names(folder)
        all_shapefile_names.update(names)
        print(f"Found {len(names)} shapefiles in {folder}")
    
    print(f"Total unique shapefile names to process: {len(all_shapefile_names)}")
    
    # Process each unique shapefile name
    for shapefile_name in sorted(all_shapefile_names):
        print(f"Processing {shapefile_name}...")
        
        gdfs_to_merge = []
        
        # Load matching shapefiles from each input folder
        for folder in input_folders:
            gdf = load_shapefile(folder, shapefile_name)
            if gdf is not None:
                gdfs_to_merge.append(gdf)
        
        if not gdfs_to_merge:
            print(f"Warning: No valid shapefiles found for {shapefile_name}")
            continue
        
        if len(gdfs_to_merge) == 1:
            print(f"Only one shapefile found for {shapefile_name}, copying as-is")
            merged_gdf = gdfs_to_merge[0]
        else:
            print(f"Merging {len(gdfs_to_merge)} shapefiles for {shapefile_name}")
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
        output_file = output_path / f"{shapefile_name}.shp"
        merged_gdf.to_file(output_file)
        print(f"Saved merged shapefile: {output_file}")

def main():
    parser = argparse.ArgumentParser(
        description="Merge shapefiles with matching names from multiple input directories"
    )
    parser.add_argument(
        "input_folders", 
        nargs="+", 
        help="One or more input folder paths containing shapefiles"
    )
    parser.add_argument(
        "--output", 
        default=OUTPUT_DIR,
        help=f"Output directory (default: {OUTPUT_DIR})"
    )
    
    args = parser.parse_args()
    
    # Validate input folders
    valid_folders = []
    for folder in args.input_folders:
        folder_path = Path(folder).expanduser()
        if folder_path.exists() and folder_path.is_dir():
            valid_folders.append(str(folder_path))
        else:
            print(f"Warning: Skipping invalid folder: {folder}")
    
    if not valid_folders:
        print("Error: No valid input folders provided")
        sys.exit(1)
    
    print(f"Processing {len(valid_folders)} input folders:")
    for folder in valid_folders:
        print(f"  - {folder}")
    print(f"Output directory: {args.output}")
    
    merge_shapefiles(valid_folders, args.output)
    print("Merging complete!")

if __name__ == "__main__":
    main()
