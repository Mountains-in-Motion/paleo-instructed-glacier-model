"""
This completes all the post processing steps that should happen after a successfull IGM Paleo simulation.
    1. Converts ice thickness to extent shape files
    2. Gets the total area from shape files and saves in csv format.
    3. Uses the IGM log files to extract and save volume in csv format.
    4. Plots the scv data.

sjurbarndon@proton.me
"""

import os
import re
import glob
import json
import argparse
import rasterio
import numpy as np
import geopandas as gpd
from pathlib import Path
from rasterio import features
from shapely.geometry import shape

from post_processing_scripts import (
    save_results_as_csv, 
    extract_outline_as_shapefile,
    plot_volume_extent_time,     
    convert_netcdf_to_csv,
)

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Extract ice thickness outlines from GeoTIFF files.')
    parser.add_argument('-i', '--input_folder', required=True, help='Input folder containing thk-*.tif files')
    parser.add_argument('-o', '--output_folder', help='Output folder for shapefiles (defaults to input folder if not specified)')
    parser.add_argument('-c', '--input_crs', required=True, help='Input CRS for data (e.g., "EPSG:32638")')
    parser.add_argument('-t', '--threshold', type=float, help='Threshold value to remove low ice thickness values')
    parser.add_argument('-r', '--target_crs', help='Target CRS for output shapefiles (default "EPSG:4326")')
    
    return parser.parse_args()

def main():

    # Parse command line arguments
    args = parse_arguments()
    
    input_folder = args.input_folder
    output_folder = args.output_folder if args.output_folder else input_folder
    input_crs = args.input_crs
    threshold = float(args.threshold) if args.threshold is not None else 5
    target_crs = args.target_crs

    print(f"Post Processing Started. Input: {args.input_folder}, output: {output_folder}, threshold: {threshold}")
    print(f"Current Ice thickness threshold is {args.threshold} \n")
    
    # Validate input folder
    if not os.path.isdir(input_folder):
        print(f"Error: {input_folder} is not a valid directory.")
        return
    
    # Create output folder if it doesn't exist
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        print(f"Created output directory: {output_folder}")


    # Generate shape files from the igm outputs
    extract_outline_as_shapefile(input_folder, output_folder, input_crs, target_crs, threshold)
    print(f"Ice extent outline extracted as shapefiles to {output_folder}")

    # Extract the result data for extent and volume and create a csv file 
    save_results_as_csv(path_to_logfile=os.path.join(input_folder, ".."), shape_files_path=output_folder, output_folder=os.path.join(input_folder, ".."))
    print(f"Result statistics saved to CSV in {output_folder}\n")

    # Make the PAF-adjusted epica CSV TODO: change 0.5 to some sort of PAF loading.
    used_paf_value = 0.5
    paf_path = "params.json"
    with open(paf_path, 'r') as params_json_file :
        loaded_json_file = json.load(params_json_file)
        used_paf_value = loaded_json_file["polar_amplification_adjustment"]
        print(f"Loaded the params.json file and retrevied the e rate: ")

    # Create paf-adjusted scv file (as a backup)
    convert_netcdf_to_csv("data/dT_epica.nc", os.path.join(input_folder, "../paf_adjusted_epica.csv"), used_paf_value)
    

    # Plot the results TODO: this needs testing for all the paths TODO: this needs updating and addit inside the plot func. TODO: 
    plot_volume_extent_time(os.path.join(input_folder, "../glacier_extent_and_volume.csv"), os.path.join(input_folder, "../climate_output.csv"), os.path.join(input_folder, "../paf_adjusted_epica.csv"), save_path=os.path.join(input_folder, "../result_overview_plot.png"))
    print(f"Result volume and extent plotted and saved in {input_folder}../result_overview_plot.png")


if __name__ == "__main__":
    main()
