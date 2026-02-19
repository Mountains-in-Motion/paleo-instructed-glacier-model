#!/usr/bin/env python3
"""
Script to copy top simulation extent shape files at LGM and Present Day to a dedicated folder. It takes two paths as input arguments. The first is the CSV file for percentage rankings and LGM year. The second is the ensemble path. 

Usage:
    python gather_top_simulation_extents.py <path_to_csv_folder> <path_to_ensemble>

Example:
    python gather_top_simulation_extents.py ~/external/saga_results/caucasus_500m_full_calibration_ensemble/
"""

import argparse
import os
import glob
import pandas as pd
import sys
import shutil
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from utils import convert_year_to_timestep, set_name_with_timestep_format

# Configurable parameters
TOP_N = 8  # Number of top simulations to extract
DESTINATION_FOLDER = os.path.expanduser("~/internal/heatmap_files_for_top_8_sims/")  # Where to copy extent files

def main():
    parser = argparse.ArgumentParser(description='Extract top simulation data and copy extent files')
    parser.add_argument('csv_folder', help='Path to folder containing the CSV file')
    parser.add_argument('ensemble_path', help='Path to calibration ensemble folder')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.csv_folder):
        print(f"Error: CSV folder {args.csv_folder} does not exist")
        sys.exit(1)
    
    if not os.path.exists(args.ensemble_path):
        print(f"Error: Ensemble path {args.ensemble_path} does not exist")
        sys.exit(1)
    
    # Find the CSV file
    csv_file = find_csv_file(args.csv_folder)
    print(f"Found CSV file: {csv_file}")
    
    # Extract simulation data
    simulation_data = extract_simulation_data(csv_file)
    
    print(f"\nTop {TOP_N} simulations:")
    for sim_id, data in simulation_data.items():
        print(f"Simulation {sim_id}: Year {data['year']}, Rank {data['rank']}")
    
    # Convert years to ICE filenames
    ice_filenames = convert_years_to_ice_filenames(simulation_data)
    
    print(f"\nConverted to ICE filenames:")
    for sim_id, data in ice_filenames.items():
        print(f"Simulation {sim_id}: {data['ice_filename']} (Year {data['year']})")
    
    # Find matching simulation folders
    simulation_folders = find_simulation_folders(args.ensemble_path, ice_filenames.keys())
    
    print(f"\nFound simulation folders:")
    for sim_id, folder_name in simulation_folders.items():
        print(f"Simulation {sim_id}: {folder_name}")
    
    # Copy extent files
    if simulation_folders:
        # Create specific destination folder based on ensemble path basename
        ensemble_basename = os.path.basename(args.ensemble_path.rstrip('/'))
        # ensemble_basename += "_test"
        specific_destination = os.path.join(DESTINATION_FOLDER, ensemble_basename+'_top_8')
        
        print(f"\nCopying extent files to {specific_destination}...")
        copied_files = copy_extent_files(args.ensemble_path, simulation_folders, 
                                       ice_filenames, specific_destination)
        
        print(f"\nSummary:")
        print(f"- Found {len(simulation_data)} top simulations")
        print(f"- Converted {len(ice_filenames)} to ICE filenames")
        print(f"- Located {len(simulation_folders)} simulation folders")
        print(f"- Copied {len(copied_files)} extent files")
        
        if copied_files:
            print(f"\nFiles copied to {specific_destination}:")
            for file_path in copied_files:
                print(f"  {os.path.basename(file_path)}")
    else:
        print("No matching simulation folders found!")
    
    return simulation_data


def find_csv_file(folder_path):
    """Find the CSV file matching the pattern *_summary_percentage_rankings.csv"""
    pattern = os.path.join(folder_path, "*_summary_percentage_rankings.csv")
    csv_files = glob.glob(pattern)
    
    if not csv_files:
        print(f"Error: No CSV file matching pattern '*_summary_percentage_rankings.csv' found in {folder_path}")
        sys.exit(1)
    elif len(csv_files) > 1:
        print(f"Warning: Multiple CSV files found, using: {csv_files[0]}")
    
    return csv_files[0]

def extract_simulation_data(csv_file_path):
    """Extract simulation data from the CSV file"""
    try:
        df = pd.read_csv(csv_file_path)
    except Exception as e:
        print(f"Error reading CSV file: {e}")
        sys.exit(1)
    
    if len(df) == 0:
        print("Error: CSV file is empty")
        sys.exit(1)
    
    # Get top N rows
    top_rows = df.head(TOP_N)
    
    simulation_data = {}
    
    for idx, row in top_rows.iterrows():
        # Get simulation ID from first column
        simulation_id = int(row.iloc[0])
        
        # Get the last column and extract year from array structure [year, area]
        last_column = row.iloc[-1]
        if isinstance(last_column, str):
            # Remove brackets and split by comma to get year (first element)
            array_content = last_column.strip('[]"')
            year_value = array_content.split(',')[0].strip()
            try:
                year = int(year_value)
            except ValueError:
                print(f"Warning: Could not parse year from '{year_value}' for simulation {simulation_id}")
                year = None
        else:
            year = last_column
        
        simulation_data[simulation_id] = {
            'year': year,
            'rank': idx + 1
        }
    
    return simulation_data

def convert_years_to_ice_filenames(simulation_data):
    """Convert years to ICE filename format using utility functions"""
    ice_filenames = {}
    
    for sim_id, data in simulation_data.items():
        if data['year'] is not None:
            try:
                timestep = convert_year_to_timestep(data['year'])
                ice_filename = set_name_with_timestep_format(timestep)
                ice_filenames[sim_id] = {
                    'ice_filename': ice_filename,
                    'year': data['year'],
                    'rank': data['rank']
                }
            except Exception as e:
                print(f"Warning: Could not convert year {data['year']} for simulation {sim_id}: {e}")
        else:
            print(f"Warning: No year data for simulation {sim_id}")
    
    return ice_filenames

def find_simulation_folders(ensemble_path, simulation_ids):
    """Find folders in ensemble path that match simulation IDs"""
    if not os.path.exists(ensemble_path):
        print(f"Error: Ensemble path {ensemble_path} does not exist")
        return {}
    
    # Get all directories in ensemble path
    all_dirs = [d for d in os.listdir(ensemble_path) 
                if os.path.isdir(os.path.join(ensemble_path, d))]
    
    matching_folders = {}
    
    for sim_id in simulation_ids:
        # Look for folders ending with the simulation ID as a complete number
        matching_dirs = [d for d in all_dirs if d.endswith(f"_{sim_id}")]
        
        if matching_dirs:
            if len(matching_dirs) == 1:
                matching_folders[sim_id] = matching_dirs[0]
            else:
                print(f"Warning: Multiple folders found for simulation {sim_id}: {matching_dirs}")
                matching_folders[sim_id] = matching_dirs[0]  # Take first match
        else:
            print(f"Warning: No folder found for simulation {sim_id}")
    
    return matching_folders

def copy_extent_files(ensemble_path, simulation_folders, ice_filenames, destination):
    """Search for and copy extent files matching ICE filenames"""
    # Create destination directory if it doesn't exist
    os.makedirs(destination, exist_ok=True)
    
    copied_files = []
    
    for sim_id, folder_name in simulation_folders.items():
        if sim_id not in ice_filenames:
            continue
            
        ice_filename = ice_filenames[sim_id]['ice_filename']
        simulation_folder_path = os.path.join(ensemble_path, folder_name)
        
        print(f"Searching for {ice_filename}.* and ICE00000.* files in {folder_name}...")
        
        # Search for files matching the ICE filename pattern (LGM files)
        extent_files = []
        ice00000_files = []
        for root, dirs, files in os.walk(simulation_folder_path):
            for file in files:
                if file.startswith(ice_filename + "."):
                    extent_files.append(os.path.join(root, file))
                elif file.startswith("ICE00000."):
                    ice00000_files.append(os.path.join(root, file))
        
        if extent_files:
            print(f"  Found {len(extent_files)} LGM files for simulation {sim_id}")
            
            # Copy each LGM file to destination
            for file_path in extent_files:
                filename = os.path.basename(file_path)
                dest_path = os.path.join(destination, f"sim_{sim_id}_LGM_{filename}")
                
                try:
                    shutil.copy2(file_path, dest_path)
                    copied_files.append(dest_path)
                    print(f"  Copied: {filename} -> {os.path.basename(dest_path)}")
                except Exception as e:
                    print(f"  Error copying {filename}: {e}")
        else:
            print(f"  No LGM extent files found for simulation {sim_id} (looking for {ice_filename}.*)")
        
        if ice00000_files:
            print(f"  Found {len(ice00000_files)} ICE00000 files for simulation {sim_id}")
            
            # Copy each ICE00000 file to destination
            for file_path in ice00000_files:
                filename = os.path.basename(file_path)
                dest_path = os.path.join(destination, f"sim_{sim_id}_PD_{filename}")
                
                try:
                    shutil.copy2(file_path, dest_path)
                    copied_files.append(dest_path)
                    print(f"  Copied: {filename} -> {os.path.basename(dest_path)}")
                except Exception as e:
                    print(f"  Error copying {filename}: {e}")
        else:
            print(f"  No ICE00000 files found for simulation {sim_id}")
    
    return copied_files


if __name__ == "__main__":
    main()
