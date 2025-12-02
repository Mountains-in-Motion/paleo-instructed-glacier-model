#!/usr/bin/env python3
"""

Ice amalgamator 9000!
Full ice-cycle median extent maker.

This script takes a folder containing a location ensemble. The script looks for ice extent shapefiles from multiple simulations
and creates a new median shape file for each step across all simulations.

Usage:
    python full_cycle_median_extent.py <path_to_folder> [csv_file_path]

Arguments:
    path_to_folder: Path to the folder containing the location ensemble
    csv_file_path: Optional path to a CSV file for rankings/calibration data

Example:
    python full_cycle_median_extent.py ~/external/caucasus_500m_full_calibration_ensemble/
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

TOP_N_SIMULATIONS = 20
OUTPUT_PATH = os.path.expanduser("~/external/median_extent_ensembles/")

def main():
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print("Usage: python full_cycle_median_extent.py <path_to_folder> [csv_file_path]")
        print("\nArguments:")
        print("  path_to_folder: Path to the folder containing the location ensemble")
        print("  csv_file_path: Optional path to a CSV file for rankings/calibration data")
        print("\nExamples:")
        print("  python full_cycle_median_extent.py ~/external/caucasus_500m_full_calibration_ensemble/")
        print("  python full_cycle_median_extent.py ~/external/caucasus_500m_full_calibration_ensemble/ ~/git_repositories/paleo_glacier/scripts/validation/caucasus_500m_full_calibration_rankings/rankings.csv")
        sys.exit(1)

    elif len(sys.argv) == 3:
        print(f"\n\tUsing ranked validation-list to select top {TOP_N_SIMULATIONS}.\n")
        USE_RANKED_LIST=True

    else: 
        print("\n\tNo CSV file for ranking provided, using all simulations in ensemble.\n")
        USE_RANKED_LIST=False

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

    # Make a new directory
    new_directory_path = os.path.join(OUTPUT_PATH, ensemble_name)
    os.makedirs(new_directory_path, exist_ok=True)
    
    print("Setting start and end year.") # Could be updated to instead search the json files or all the shape files.
    #start_year = -140_000
    start_year = -27_300
    end_year = -27_100
    time_step_interval = 100

    simulation_numbers_to_check=[]
    if USE_RANKED_LIST:
        print(f"Making simulation # list of top {TOP_N_SIMULATIONS}...")
        rank_file = pd.read_csv(csv_file_path)
        sim_rank_numbers = rank_file['Simulation'].tolist()
        simulation_numbers_to_check = sim_rank_numbers[0:TOP_N_SIMULATIONS]
        print(f"sims: {simulation_numbers_to_check}")
    else:
        print("Compiling list of all simulation numbers...")
        simulation_numbers_to_check=list(range(1,27+1)) #TODO: replace 27 with a search for the number of sims in the ensemble folder
        print(f"sims: {simulation_numbers_to_check}")

    
    print(f"\nProcessing full cycle from the year {start_year} to {end_year}:")
    for current_year in range(start_year, end_year+1, time_step_interval):
        time_step_name = convert_year_to_timestep(current_year)
        file_name = set_name_with_timestep_format(time_step_name) + ".shp"
        #print(f"Year: {current_year} Step: {time_step_name}, filename: {file_name}") #debugging print statement

        shape_files = []
        for simulation_number in simulation_numbers_to_check:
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

        # Calculate and save median of each step/year:
        print(f"Processing step with new file name: {file_name}")
        save_path = os.path.join(new_directory_path, file_name)
        median_of_shape_files_raster(shape_files, save_path)

    #Finished
    print(f"Processing complete, new files in: \n\n\t{new_directory_path}\n")

def median_of_shape_files(shape_file_list, save_path):
    if not shape_file_list:
        print("No shape files to process - skipping this timestep")
        return

    # Reproject to a projected coordinate system for consistent meter-based measurements
    original_crs = shape_file_list[0].crs
    
    # Find appropriate UTM zone based on bounds center
    center_lon = (shape_file_list[0].total_bounds[0] + shape_file_list[0].total_bounds[2]) / 2
    center_lat = (shape_file_list[0].total_bounds[1] + shape_file_list[0].total_bounds[3]) / 2
    utm_zone = int((center_lon + 180) / 6) + 1
    hemisphere = 'north' if center_lat >= 0 else 'south'
    utm_crs = f'EPSG:326{utm_zone:02d}' if hemisphere == 'north' else f'EPSG:327{utm_zone:02d}'
    
    # Reproject all geometries to UTM
    reprojected_geoms = []
    for gdf in shape_file_list:
        gdf_utm = gdf.to_crs(utm_crs)
        reprojected_geoms.append(gdf_utm.union_all())
    
    all_bounds = unary_union(reprojected_geoms).bounds # (minx, miny, maxx, maxy)
    
    print(f"DEBUG: Found {len(reprojected_geoms)} geometries")
    print(f"DEBUG: Reprojected to {utm_crs}")
    print(f"DEBUG: Bounds: {all_bounds}")
    print(f"DEBUG: Width: {all_bounds[2] - all_bounds[0]:.2f}m, Height: {all_bounds[3] - all_bounds[1]:.2f}m")

    # Create grid points (now in meters)
    resolution = 500 # 500m grid
    xs = np.arange(all_bounds[0], all_bounds[2], resolution)
    ys = np.arange(all_bounds[1], all_bounds[3], resolution)
    
    print(f"DEBUG: Grid size: {len(ys)} x {len(xs)} (resolution: {resolution}m)")

    #count how many polygons contain each grid piont
    grid_counts = np.zeros((len(ys), len(xs)))

    for i, y in enumerate(ys):
        if i % 100 == 0:  #progess indications
            print(f"DEBUG: Processing row {i}/{len(ys)}")
        for j, x in enumerate(xs):
            point = Point(x, y)
            count = sum(1 for geom in reprojected_geoms if geom.contains(point))
            grid_counts[i, j] = count

    # Keep points that appear in ≥50% (median) or ≥mean (average)
    threshold = len(reprojected_geoms) * 0.3  # 30% for median?
    print(f"DEBUG: Threshold: {threshold} out of {len(reprojected_geoms)} geometries")
    print(f"DEBUG: Grid counts range: {grid_counts.min()} to {grid_counts.max()}")
    binary_grid = (grid_counts >= threshold).astype(int)
    print(f"DEBUG: Binary grid has {np.sum(binary_grid)} cells above threshold")

    # Check if grid is large enough for contour finding
    if binary_grid.shape[0] < 2 or binary_grid.shape[1] < 2:
        print(f"Grid too small ({binary_grid.shape}) - skipping this timestep")
        return

    # Convert grid to polygon using contours
    contours = measure.find_contours(binary_grid, 0.5)

    # Convert contours to shapely polygons
    polygons = []
    print(f"DEBUG: Found {len(contours)} contours")
    for i, contour in enumerate(contours):
        # Convert pixel coordinates back to real coordinates
        coords = []
        for point in contour:
            y_idx, x_idx = point
            real_x = all_bounds[0] + x_idx * resolution
            real_y = all_bounds[1] + y_idx * resolution
            coords.append((real_x, real_y))
        
        # Create polygon (need at least 3 points)
        if len(coords) >= 3:
            polygon = Polygon(coords)
            # Only keep polygons larger than 1 km² to filter noise
            if polygon.area > 1000000:  # 1 km² in m²
                polygons.append(polygon)
                # if len(polygons) <= 10:  # Only print first 10 to avoid spam
                #     print(f"DEBUG: Contour {i}: {len(coords)} points, area: {polygon.area:.0f} m²")

    print(f"DEBUG: Created {len(polygons)} valid polygons")
    
    # Combine all polygons (in case there are multiple regions)
    if polygons:
        median_geometry = unary_union(polygons)
        print(f"DEBUG: Final geometry type: {type(median_geometry)}, area: {median_geometry.area:.0f} m²")
        
        # Create GeoDataFrame in UTM, then reproject back to original CRS
        median_gdf_utm = gpd.GeoDataFrame([{'id': 1}], geometry=[median_geometry], crs=utm_crs)
        median_gdf = median_gdf_utm.to_crs(original_crs)
        median_gdf.to_file(save_path)
        print(f"Median shapefile saved! Based on {len(reprojected_geoms)} simulations.")
    else:
        print("No polygons created - check your threshold or data")

def median_of_shape_files_raster(shape_file_list, save_path):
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
        # resolution = 0.005  # degrees (~500m)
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
    
    # Apply threshold for median (30% = 0.3 * num_simulations)
    threshold = len(shape_file_list) * 0.3
    median_raster = (ice_count >= threshold).astype(np.uint8)
    
    print(f"DEBUG: Threshold: {threshold}, Median pixels: {np.sum(median_raster)}")
    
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
        
        # Create smoothed version
        create_smoothed_version(median_gdf, save_path, original_crs, all_bounds)
    else:
        print("No polygons created from raster")

def create_smoothed_version(median_gdf, original_save_path, original_crs, all_bounds):
    """Create a smoothed version of the median shapefile and save in separate folder."""
    
    # Create smoothed folder path
    original_dir = os.path.dirname(original_save_path)
    smoothed_dir = original_dir + "_smoothed"
    os.makedirs(smoothed_dir, exist_ok=True)
    
    filename = os.path.basename(original_save_path)
    smoothed_save_path = os.path.join(smoothed_dir, filename)
    
    try:
        # Apply smoothing using buffer(0) to fix topology, then simplify
        smoothed_gdf = median_gdf.copy()
        
        # Reproject to UTM for proper distance-based operations if in geographic CRS
        working_crs = original_crs
        if original_crs.to_string().startswith('EPSG:4'):  # Geographic CRS
            # Find appropriate UTM zone for smoothing operations
            center_lon = (all_bounds[0] + all_bounds[2]) / 2
            center_lat = (all_bounds[1] + all_bounds[3]) / 2
            utm_zone = int((center_lon + 180) / 6) + 1
            hemisphere = 'north' if center_lat >= 0 else 'south'
            working_crs = f'EPSG:326{utm_zone:02d}' if hemisphere == 'north' else f'EPSG:327{utm_zone:02d}'
            smoothed_gdf = smoothed_gdf.to_crs(working_crs)
        
        # Set smoothing parameters in meters
        tolerance = 400 # 200m simplification (more aggressive)
        buffer_size = 500  # 150m buffer for smoothing (more aggressive)
        
        # Clean up geometry and smooth
        smoothed_gdf['geometry'] = smoothed_gdf.geometry.buffer(0)  # Fix topology issues
        smoothed_gdf['geometry'] = smoothed_gdf.geometry.simplify(tolerance, preserve_topology=True)
        
        # Buffer out then in to smooth sharp edges (more aggressive smoothing)
        smoothed_gdf['geometry'] = smoothed_gdf.geometry.buffer(buffer_size)
        smoothed_gdf['geometry'] = smoothed_gdf.geometry.buffer(-buffer_size)
        
        # Reproject back to original CRS if we changed it
        if working_crs != original_crs:
            smoothed_gdf = smoothed_gdf.to_crs(original_crs)
        
        # Remove any invalid geometries
        smoothed_gdf = smoothed_gdf[smoothed_gdf.geometry.is_valid & ~smoothed_gdf.geometry.is_empty]
        
        if len(smoothed_gdf) > 0:
            smoothed_gdf.to_file(smoothed_save_path)
            print(f"Smoothed version saved: {smoothed_save_path}")
        else:
            print("Warning: Smoothing resulted in empty geometries")
            
    except Exception as e:
        print(f"Error creating smoothed version: {e}")

if __name__ == "__main__":
    main()
