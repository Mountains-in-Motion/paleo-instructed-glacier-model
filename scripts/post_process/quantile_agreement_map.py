#!/usr/bin/env python3
"""
Ice amalgamator 9000!

This script takes a folder containing a location ensemble. The script looks for ice extent shapefiles from multiple simulations
and creates a quantile division of the top N (multiplum of 4) simulations. The quantiles are individually used for a frequency 
map / agreement map. For one frequency map, each shape file is used for each step across all simulations.

Usage:
    python full_cycle_median_extent.py <path_to_folder> [csv_file_path]

Arguments:
    path_to_folder: Path to the folder containing the location ensemble
    csv_file_path: Optional path to a CSV file for rankings/calibration data

Example:
    python full_cycle_median_extent.py ~/external/saga_results/caucasus_500m_full_calibration_ensemble/...
    python full_cycle_median_extent.py ~/external/caucasus_500m_full_calibration_ensemble/ ~/git_repositories/paleo_glacier/scripts/validation/caucasus_500m_full_calibration_rankings/rankings.csv
"""

import sys
import os
import numpy as np
import pandas as pd
import geopandas as gpd
from pathlib import Path
from shapely.geometry import Point, Polygon, shape
from shapely.ops import unary_union
from utils import convert_year_to_timestep, set_name_with_timestep_format
from skimage import measure
import rasterio
from rasterio.features import rasterize, shapes
from rasterio.transform import from_bounds

TOP_N_SIMULATIONS = 16

start_year = -27_300
end_year = -27_100
# start_year = -140_000
# end_year = 2000
time_step_interval = 100

OUTPUT_PATH = os.path.expanduser("~/external/median_extent_ensembles/")



def main():
    if len(sys.argv) != 3:
        print("Usage: python full_cycle_median_extent.py <path_to_folder> [csv_file_path]")
        print("\nArguments:")
        print("  path_to_folder: Path to the folder containing the location ensemble")
        print("  csv_file_path: Optional path to a CSV file for rankings/calibration data")
        print("\nExamples:")
        print("  python full_cycle_median_extent.py ~/external/caucasus_500m_full_calibration_ensemble/")
        print("  python full_cycle_median_extent.py ~/external/caucasus_500m_full_calibration_ensemble/ ~/git_repositories/paleo_glacier/scripts/validation/caucasus_500m_full_calibration_rankings/rankings.csv")
        sys.exit(1)
    else:
        print(f"\n\tUsing ranked validation-list to select top {TOP_N_SIMULATIONS}.\n")

    folder_path = sys.argv[1]
    csv_file_path = sys.argv[2] if len(sys.argv) == 3 else None
    
    if not os.path.isdir(folder_path):
        print(f"Error: {folder_path} is not a valid directory")
        sys.exit(1)
    
    if csv_file_path and not os.path.isfile(csv_file_path):
        print(f"Error: {csv_file_path} is not a valid CSV file")
        sys.exit(1)
    
    print(f"Processing folder: {folder_path}")
    if csv_file_path:
        print(f"Using CSV file: {csv_file_path}")
    print()
    
    # Extract location name from folder path
    ensemble_name = Path(folder_path).name
    print(f"Ensemble: {ensemble_name}\n")

    # Define threshold values
    quantiles = [0.25, 0.50, 0.75]
    # quantiles = [0.25]
    print(f"Processing quantiles: {quantiles}\n")
    

    print(f"Setting start and end year: {start_year} to {end_year} at {time_step_interval} time step interval") 


    print(f"Making simulation # list of top {TOP_N_SIMULATIONS}...")
    simulation_numbers_to_check=[]
    rank_file = pd.read_csv(csv_file_path)
    sim_rank_numbers = rank_file['Simulation'].tolist()
    simulation_numbers_to_check = sim_rank_numbers[0:TOP_N_SIMULATIONS]
    print(f"sims: {simulation_numbers_to_check}")


    for quant in quantiles:
        print(f"Making simulation list for quantile {quant}...")
        amount_in_quantile = int(TOP_N_SIMULATIONS * quant)
        quantile_simulation_list =  simulation_numbers_to_check[0:amount_in_quantile]
        print(f"quantile_simulation_list: {quantile_simulation_list}")

        print(f"Making agreement map of quantile {quant}...")
        create_agreement_map(quant, quantile_simulation_list, folder_path, ensemble_name)

    #Finished
    print(f"Processing complete, new files in threshold directories under: \n\n\t{OUTPUT_PATH}\n")
    for quant in quantiles:
        quantile_directory = os.path.join(OUTPUT_PATH, f"{ensemble_name}_quantile_{quant:.2f}")
        print(f"\t{quantile_directory}")

def create_agreement_map(quantile_step, quantile_simulation_list, folder_path, ensemble_name):
    print(f"\nProcessing full cycle from the year {start_year} to {end_year}:")
    for current_year in range(start_year, end_year+1, time_step_interval):
        time_step_name = convert_year_to_timestep(current_year)
        file_name = set_name_with_timestep_format(time_step_name) + ".shp"
        #print(f"Year: {current_year} Step: {time_step_name}, filename: {file_name}") #debugging print statement

        shape_files = []
        for simulation_number in quantile_simulation_list:
            base_path = Path(folder_path)
            pattern = f"*_{simulation_number}/results/*/ice_extent_shape_files/{file_name}"
            matching_paths = list(base_path.glob(pattern))

            if not matching_paths:
                continue #This ends the current iteration of the inner loop
            
            if len(matching_paths) > 1:
                print(f"Warning: Found {len(matching_paths)} matching paths for simulation {simulation_number}")
            
            shapefile_path = matching_paths[0] # first match, should only be one...
            
            try:
                loaded_shape = gpd.read_file(shapefile_path)
            except Exception as e:
                print(f"Error reading {shapefile_path}: {str(e)}")
                continue

            if loaded_shape.empty:
                print(f"No ice found in the year {current_year} -- {file_name}")
                continue

            # Actual file has been found:
            #print(f"Simulation: {simulation_number}, File: {file_name}")
            shape_files.append(loaded_shape) 

        print(f"Processing step with file name: {file_name}")
        quantile_dir = os.path.join(OUTPUT_PATH, f"{ensemble_name}_quantile_{quantile_step:.2f}")
        os.makedirs(quantile_dir, exist_ok=True)
        
        save_path = os.path.join(quantile_dir, file_name)
        create_median_shapefile(shape_files, save_path)


def create_median_shapefile(shape_file_list, save_path, threshold_fraction=0.5):
    """Create median shapefile using raster-based approach."""
    
    if not shape_file_list:
        print("No shape files to process - skipping this timestep")
        return

    # Get original CRS and calculate bounds
    original_crs = shape_file_list[0].crs
    
    # Calculate combined bounds from all shapefiles
    all_bounds = None
    for gdf in shape_file_list:
        if all_bounds is None:
            all_bounds = gdf.total_bounds
        else:
            all_bounds = [
                min(all_bounds[0], gdf.total_bounds[0]),  # minx
                min(all_bounds[1], gdf.total_bounds[1]),  # miny
                max(all_bounds[2], gdf.total_bounds[2]),  # maxx
                max(all_bounds[3], gdf.total_bounds[3])   # maxy
            ]
    
    # Set up raster parameters
    if original_crs.to_string().startswith('EPSG:4'):  # Geographic CRS
        resolution = 0.001  # degrees (~500m)
        print(f"Using resolution: {resolution} in degrees")
    else:  # Projected CRS
        resolution = 500  # meters
        print(f"Using resolution: {resolution} in meters")
    
    width = int((all_bounds[2] - all_bounds[0]) / resolution) + 1
    height = int((all_bounds[3] - all_bounds[1]) / resolution) + 1
    
    print(f"DEBUG: Raster dimensions: {height} x {width} (resolution: {resolution})")
    print(f"DEBUG: Processing {len(shape_file_list)} shapefiles")
    
    # Create transform
    transform = from_bounds(all_bounds[0], all_bounds[1], all_bounds[2], all_bounds[3], width, height)
    
    # Rasterize each shapefile and count ice presence
    ice_count = np.zeros((height, width), dtype=np.uint8)
    
    for i, gdf in enumerate(shape_file_list):
        # Rasterize: ice=1, holes/background=0
        raster = rasterize(
            [(geom, 1) for geom in gdf.geometry],
            out_shape=(height, width),
            transform=transform,
            fill=0,
            dtype=np.uint8
        )
        ice_count += raster
        if i < 5:  # Debug first few
            print(f"DEBUG: Shapefile {i+1}: {np.sum(raster)} ice pixels")
    
    print(f"DEBUG: Ice count range: {ice_count.min()} to {ice_count.max()}")
    
    # Apply threshold for median
    threshold = len(shape_file_list) * threshold_fraction
    median_raster = (ice_count >= threshold).astype(np.uint8)
    
    print(f"DEBUG: Threshold fraction: {threshold_fraction}, Threshold: {threshold}, Median pixels: {np.sum(median_raster)}")
    
    # Convert back to polygons (preserves holes automatically)
    polygons = []
    for geom_dict, value in shapes(median_raster, transform=transform):
        if value == 1:  # Ice areas
            polygons.append(shape(geom_dict))
    
    print(f"DEBUG: Created {len(polygons)} polygon features")
    
    if polygons:
        # Create GeoDataFrame and save
        median_gdf = gpd.GeoDataFrame(
            [{'id': i} for i in range(len(polygons))], 
            geometry=polygons, 
            crs=original_crs
        )
        median_gdf.to_file(save_path)
        
        # Calculate area properly (reproject to UTM if needed)
        if original_crs.to_string().startswith('EPSG:4'):  # Geographic CRS
            # Find appropriate UTM zone for area calculation
            center_lon = (all_bounds[0] + all_bounds[2]) / 2
            center_lat = (all_bounds[1] + all_bounds[3]) / 2
            utm_zone = int((center_lon + 180) / 6) + 1
            hemisphere = 'north' if center_lat >= 0 else 'south'
            utm_crs = f'EPSG:326{utm_zone:02d}' if hemisphere == 'north' else f'EPSG:327{utm_zone:02d}'
            total_area = median_gdf.to_crs(utm_crs).geometry.area.sum()
            print(f"Median shapefile saved! {len(polygons)} features, total area: {total_area/1e6:.2f} km²")
        else:
            total_area = median_gdf.geometry.area.sum()
            print(f"Median shapefile saved! {len(polygons)} features, total area: {total_area/1e6:.2f} km²")
    else:
        print("No polygons created from raster")

if __name__ == "__main__":
    main()
