#!/usr/bin/env python3
"""
Script to plot glacier extent shape files from calibration ensemble.
Creates a grid of spatial plots showing LGM extents for each calibration run,
plus an additional plot showing areas never covered by ice.
"""

import os
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from shapely.ops import unary_union
import numpy as np

# ============================================================================
# CONFIGURATION - Modify these paths
# ============================================================================

# Path to the calibration ensemble folder
ENSEMBLE_PATH = os.path.expanduser("~/internal/saga_results/caucasus_full_calibration")

# Path to the CSV file with LGM years
LGM_CSV_PATH = os.path.expanduser("../../validation/caucasus_calibration_rankings/caucasus_lgm_year.csv")

# Output figure path
OUTPUT_PATH = "glacier_extent_ensemble.png"

# Figure settings
FIGURE_DPI = 300
FIGURE_SIZE = (20, 24)  # Width, height in inches for 5x6 grid (27 plots + 1 coverage plot)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def convert_year_to_filename(year):
    """
    Converts the year to shape file name format.
    
    Examples:
    - ICE00000.shp (present-day: the year 2000) 
    - ICE00010.shp (100 years ago)
    - ICE00100.shp (1000 years ago)
    - ICE01000.shp (10,000 years ago) 
    - ICE02920.shp (year -27200)
    
    Args:
        year: Year value (can be negative)
        
    Returns:
        Filename string (e.g., 'ICE02920')
    """
    present_year = 2000            
    year = int(year)
    
    if year < 0:
        difference_to_present = abs(year) + present_year
    else:
        difference_to_present = present_year - year 
    
    timestep_number = difference_to_present / 10
    time_step = int(timestep_number)
    time_step_format = f"ICE{time_step:05d}"
    
    return time_step_format


def load_lgm_data(csv_path):
    """
    Load LGM year data from CSV file.
    
    Args:
        csv_path: Path to CSV file
        
    Returns:
        DataFrame with columns: calibration_number, lgm_year, area
    """
    df = pd.read_csv(csv_path, header=None, names=['calibration_number', 'lgm_year', 'area'])
    return df


def get_shapefile_path(ensemble_path, calibration_num, year):
    """
    Construct the full path to a shape file.
    
    Args:
        ensemble_path: Base path to ensemble folder
        calibration_num: Calibration number (1-27)
        year: Year value
        
    Returns:
        Full path to the .shp file
    """
    filename = convert_year_to_filename(year)
    shapefile_path = os.path.join(
        ensemble_path,
        f"caucasus_calibration_{calibration_num}",
        "results",
        f"caucasus_calibration_{calibration_num}_result",
        "ice_extent_shape_files",
        f"{filename}.shp"
    )
    return shapefile_path


def load_all_extents(ensemble_path, lgm_data):
    """
    Load all LGM extent shape files.
    
    Args:
        ensemble_path: Base path to ensemble folder
        lgm_data: DataFrame with LGM years for each calibration
        
    Returns:
        Dictionary mapping calibration_number to GeoDataFrame
    """
    extents = {}
    
    for idx, row in lgm_data.iterrows():
        cal_num = int(row['calibration_number'])
        lgm_year = row['lgm_year']
        
        shapefile_path = get_shapefile_path(ensemble_path, cal_num, lgm_year)
        
        if os.path.exists(shapefile_path):
            try:
                gdf = gpd.read_file(shapefile_path)
                extents[cal_num] = gdf
                print(f"✓ Loaded calibration {cal_num}: {os.path.basename(shapefile_path)} (year {lgm_year})")
            except Exception as e:
                print(f"✗ Error loading calibration {cal_num}: {e}")
        else:
            print(f"✗ File not found for calibration {cal_num}: {shapefile_path}")
    
    return extents


def compute_union_and_complement(extents):
    """
    Compute the union of all extents (ever covered) and identify areas 
    never covered by creating a bounding box complement.
    
    Args:
        extents: Dictionary of GeoDataFrames
        
    Returns:
        Tuple of (union_gdf, complement_gdf) - GeoDataFrames for union and complement
    """
    all_geometries = []
    
    for cal_num, gdf in extents.items():
        all_geometries.extend(gdf.geometry.tolist())
    
    # Create union of all geometries
    union_geom = unary_union(all_geometries)
    
    # Get the CRS from the first extent
    first_gdf = list(extents.values())[0]
    
    # Create GeoDataFrame for union
    union_gdf = gpd.GeoDataFrame(geometry=[union_geom], crs=first_gdf.crs)
    
    # Create a bounding box around the union with some padding
    bounds = union_geom.bounds  # (minx, miny, maxx, maxy)
    x_range = bounds[2] - bounds[0]
    y_range = bounds[3] - bounds[1]
    padding = 0.1  # 10% padding
    
    from shapely.geometry import box
    bbox = box(
        bounds[0] - x_range * padding,
        bounds[1] - y_range * padding,
        bounds[2] + x_range * padding,
        bounds[3] + y_range * padding
    )
    
    # Compute the complement (areas in bbox but not in union)
    complement_geom = bbox.difference(union_geom)
    
    # Create GeoDataFrame for complement
    complement_gdf = gpd.GeoDataFrame(geometry=[complement_geom], crs=first_gdf.crs)
    
    return union_gdf, complement_gdf


def plot_extents(extents, lgm_data, output_path):
    """
    Create a grid of plots showing all LGM extents plus union and complement plots.
    
    Args:
        extents: Dictionary of GeoDataFrames
        lgm_data: DataFrame with LGM years
        output_path: Path to save the figure
    """
    n_calibrations = len(extents)
    
    # Create 5 columns, calculate rows needed (add 2 for union and complement plots)
    ncols = 5
    nrows = int(np.ceil((n_calibrations + 2) / ncols))
    
    fig, axes = plt.subplots(nrows, ncols, figsize=FIGURE_SIZE)
    axes = axes.flatten()
    
    # Get global bounds for consistent extent across all plots
    all_bounds = []
    for gdf in extents.values():
        all_bounds.append(gdf.total_bounds)
    
    all_bounds = np.array(all_bounds)
    global_minx, global_miny = all_bounds[:, 0].min(), all_bounds[:, 1].min()
    global_maxx, global_maxy = all_bounds[:, 2].max(), all_bounds[:, 3].max()
    
    # Add some padding (5%)
    x_range = global_maxx - global_minx
    y_range = global_maxy - global_miny
    padding = 0.05
    global_minx -= x_range * padding
    global_maxx += x_range * padding
    global_miny -= y_range * padding
    global_maxy += y_range * padding
    
    # Plot each calibration
    for idx, (cal_num, gdf) in enumerate(sorted(extents.items())):
        ax = axes[idx]
        
        # Get LGM year for title
        lgm_year = lgm_data[lgm_data['calibration_number'] == cal_num]['lgm_year'].values[0]
        area = lgm_data[lgm_data['calibration_number'] == cal_num]['area'].values[0]
        
        # Plot extent
        gdf.plot(ax=ax, color='steelblue', edgecolor='navy', linewidth=0.5, alpha=0.7)
        
        # Set extent
        ax.set_xlim(global_minx, global_maxx)
        ax.set_ylim(global_miny, global_maxy)
        
        # Title with calibration number and LGM year
        ax.set_title(f"Cal {cal_num}\nLGM: {int(lgm_year)} yr\nArea: {area:.0f} km²", 
                     fontsize=9, pad=5)
        
        # Remove axis labels to save space
        ax.set_xlabel('')
        ax.set_ylabel('')
        ax.tick_params(labelsize=7)
        
        # Equal aspect ratio
        ax.set_aspect('equal')
    
    # Compute union and complement
    union_gdf, complement_gdf = compute_union_and_complement(extents)
    
    # Plot the union (ever covered area)
    union_ax = axes[n_calibrations]
    union_gdf.plot(ax=union_ax, color='darkred', edgecolor='maroon', 
                   linewidth=0.5, alpha=0.7)
    
    union_ax.set_xlim(global_minx, global_maxx)
    union_ax.set_ylim(global_miny, global_maxy)
    union_ax.set_title("Union: Ever Covered by Ice\n(at least 1 calibration)", 
                         fontsize=9, fontweight='bold', pad=5)
    union_ax.set_xlabel('')
    union_ax.set_ylabel('')
    union_ax.tick_params(labelsize=7)
    union_ax.set_aspect('equal')
    
    # Plot the complement (never covered area)
    complement_ax = axes[n_calibrations + 1]
    complement_gdf.plot(ax=complement_ax, color='lightgray', edgecolor='darkgray', 
                        linewidth=0.5, alpha=0.7)
    
    complement_ax.set_xlim(global_minx, global_maxx)
    complement_ax.set_ylim(global_miny, global_maxy)
    complement_ax.set_title("Complement: Never Covered by Ice\n(no calibrations)", 
                           fontsize=9, fontweight='bold', pad=5)
    complement_ax.set_xlabel('')
    complement_ax.set_ylabel('')
    complement_ax.tick_params(labelsize=7)
    complement_ax.set_aspect('equal')
    
    # Hide unused subplots
    for idx in range(n_calibrations + 2, len(axes)):
        axes[idx].axis('off')
    
    # Overall title
    fig.suptitle('Glacier Extent at LGM - Caucasus Calibration Ensemble', 
                 fontsize=16, fontweight='bold', y=0.995)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=FIGURE_DPI, bbox_inches='tight')
    print(f"\n✓ Figure saved to: {output_path}")
    plt.close()


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function."""
    
    print("=" * 70)
    print("Glacier Extent Ensemble Plotting")
    print("=" * 70)
    
    # Check paths exist
    if not os.path.exists(ENSEMBLE_PATH):
        print(f"\n✗ ERROR: Ensemble path does not exist: {ENSEMBLE_PATH}")
        return
    
    if not os.path.exists(LGM_CSV_PATH):
        print(f"\n✗ ERROR: LGM CSV file does not exist: {LGM_CSV_PATH}")
        return
    
    # Load LGM data
    print(f"\nLoading LGM data from: {LGM_CSV_PATH}")
    lgm_data = load_lgm_data(LGM_CSV_PATH)
    print(f"✓ Found {len(lgm_data)} calibration runs")
    
    # Load all extent shape files
    print(f"\nLoading shape files from: {ENSEMBLE_PATH}")
    extents = load_all_extents(ENSEMBLE_PATH, lgm_data)
    
    if len(extents) == 0:
        print("\n✗ ERROR: No shape files were loaded successfully")
        return
    
    print(f"\n✓ Successfully loaded {len(extents)} extent files")
    
    # Create plots
    print(f"\nCreating plots...")
    plot_extents(extents, lgm_data, OUTPUT_PATH)
    
    print("\n" + "=" * 70)
    print("Done!")
    print("=" * 70)


if __name__ == "__main__":
    main()
