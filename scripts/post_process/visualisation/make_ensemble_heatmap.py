#!/usr/bin/env python3
"""
Ice Extent Overlap Visualization Script

This script takes a folder containing ice extent shapefiles from multiple simulations
and creates a heatmap showing the overlap/frequency of ice coverage across all simulations.

Usage:
    python make_ensemble_heatmap.py <path_to_folder>

Example:
    python make_ensemble_heatmap.py ~/internal/top_simulations_extent_files/caucasus_500m_full_calibration_ensemble/
"""

import sys
import os
from pathlib import Path
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import rasterio
from rasterio import features
from rasterio.transform import from_bounds

EXCLUDE_PD = False

def main():
    if len(sys.argv) != 2:
        print("Usage: python ice_extent_overlap.py <path_to_folder>")
        print("\nExample:")
        print("  python ice_extent_overlap.py ~/internal/top_simulations_extent_files/caucasus_500m_full_calibration_ensemble/")
        sys.exit(1)
    
    folder_path = sys.argv[1]
    
    if not os.path.isdir(folder_path):
        print(f"Error: {folder_path} is not a valid directory")
        sys.exit(1)
    
    print(f"Processing folder: {folder_path}\n")
    
    # Extract location name from folder path
    location_name = Path(folder_path).name
    
    # Find shapefiles
    shapefiles_LGM = find_shapefiles_LGM(folder_path)
    # Load data and get extent
    gdfs_LGM, crs_LGM, bounds_LGM = load_and_combine_extents(shapefiles_LGM)

    # Calculate resolution (500m per pixel)
    target_resolution_meters = 500  # meters per pixel
    resolution_LGM, nrows_LGM, ncols_LGM = calculate_resolution(bounds_LGM, crs_LGM, target_resolution_meters)
    
    # Create overlap heatmap
    heatmap_LGM = create_overlap_heatmap(gdfs_LGM, bounds_LGM, resolution_LGM, nrows_LGM, ncols_LGM)

    # Create output filenames
    png_output = Path(folder_path) / f"{location_name}_overlap_heatmap.png"
    tif_output_LGM = Path(folder_path) / f"{location_name}_heatmap_LGM.tif"
    
    # Save raster as GeoTIFF
    save_raster(heatmap_LGM, bounds_LGM, crs_LGM, resolution_LGM, nrows_LGM, ncols_LGM, tif_output_LGM)
    
    if not EXCLUDE_PD:
        shapefiles_PD = find_shapefiles_PD(folder_path)
        gdfs_PD, crs_PD, bounds_PD = load_and_combine_extents(shapefiles_PD)
        resolution_PD, nrows_PD, ncols_PD = calculate_resolution(bounds_PD, crs_PD, target_resolution_meters)
        heatmap_PD = create_overlap_heatmap(gdfs_PD, bounds_PD, resolution_PD, nrows_PD, ncols_PD)
        tif_output_PD = Path(folder_path) / f"{location_name}_heatmap_PD.tif"
        save_raster(heatmap_PD, bounds_PD, crs_PD, resolution_PD, nrows_PD, ncols_PD, tif_output_PD)
    
    
    
    # Plot and save PNG
    #plot_overlap(overlap, bounds, crs, png_output, location_name)
    
    print("\n Processing complete!")

def find_shapefiles_LGM(folder_path):
    """Find all sim_*_ICE02920.shp files in the folder."""
    folder = Path(folder_path)
    shapefiles = sorted(folder.glob("sim_*_LGM_ICE*.shp"))
    
    if not shapefiles:
        raise ValueError(f"No shapefiles matching pattern 'sim_*_ICE*.shp' found in {folder_path}")
    
    print(f"Found {len(shapefiles)} shapefiles:")
    for shp in shapefiles:
        print(f"  - {shp.name}")
    
    return shapefiles

def find_shapefiles_PD(folder_path):
    """Find all sim_*_ICE02920.shp files in the folder."""
    folder = Path(folder_path)
    shapefiles = sorted(folder.glob("sim_*_PD_ICE*.shp"))
    
    if not shapefiles:
        raise ValueError(f"No shapefiles matching pattern 'sim_*_ICE*.shp' found in {folder_path}")
    
    print(f"Found {len(shapefiles)} shapefiles:")
    for shp in shapefiles:
        print(f"  - {shp.name}")
    
    return shapefiles

def load_and_combine_extents(shapefiles):
    """Load all shapefiles and get combined extent and CRS."""
    gdfs = []
    
    for shp in shapefiles:
        gdf = gpd.read_file(shp)
        gdfs.append(gdf)
    
    # Get CRS from first file (all should be the same)
    crs = gdfs[0].crs
    print(f"\nCoordinate Reference System: {crs}")
    
    # Get combined bounds (minx, miny, maxx, maxy)
    all_bounds = [gdf.total_bounds for gdf in gdfs]
    minx = min(b[0] for b in all_bounds)
    miny = min(b[1] for b in all_bounds)
    maxx = max(b[2] for b in all_bounds)
    maxy = max(b[3] for b in all_bounds)
    
    combined_bounds = (minx, miny, maxx, maxy)
    print(f"Combined extent: {combined_bounds}")
    
    return gdfs, crs, combined_bounds


def calculate_resolution(bounds, crs, target_resolution_meters=500):
    """Calculate raster dimensions for a fixed pixel resolution in meters."""
    minx, miny, maxx, maxy = bounds
    width = maxx - minx
    height = maxy - miny
    
    # Detect coordinate system units
    crs_string = str(crs).lower()
    print(f"\nCRS: {crs}")
    
    # Convert target resolution to coordinate system units
    if 'utm' in crs_string or 'epsg:326' in crs_string or 'epsg:327' in crs_string:
        # UTM zones - units are meters
        resolution = target_resolution_meters
        print(f"UTM coordinate system detected - using {resolution}m resolution")
    elif 'epsg:4326' in crs_string or 'wgs84' in crs_string:
        # Geographic coordinates - convert meters to degrees (rough approximation)
        resolution = target_resolution_meters / 111000  # ~111km per degree
        print(f"Geographic coordinate system detected - using {resolution:.6f}° resolution")
    else:
        # Try to detect from extent size - if very small numbers, likely geographic
        if width < 10 and height < 10:
            # Likely geographic coordinates
            resolution = target_resolution_meters / 111000
            print(f"Small extent detected (likely geographic) - using {resolution:.6f}° resolution")
        else:
            # Assume projected coordinates in meters
            resolution = target_resolution_meters
            print(f"Large extent detected (likely projected) - using {resolution}m resolution")
    
    # Calculate raster dimensions
    ncols = int(np.ceil(width / resolution))
    nrows = int(np.ceil(height / resolution))
    
    print(f"Extent: width={width:.6f}, height={height:.6f}")
    print(f"Raster dimensions: {ncols} x {nrows} pixels")
    print(f"Pixel resolution: {resolution:.6f} coordinate units")
    print(f"Effective pixel size: width/ncols={width/ncols:.6f}, height/nrows={height/nrows:.6f}")
    
    return resolution, nrows, ncols


def rasterize_extent(gdf, bounds, resolution, nrows, ncols):
    """Rasterize a single ice extent shapefile."""
    minx, miny, maxx, maxy = bounds
    
    # Create transform
    transform = from_bounds(minx, miny, maxx, maxy, ncols, nrows)
    
    # Rasterize - fill polygons with value 1
    shapes = ((geom, 1) for geom in gdf.geometry)
    raster = features.rasterize(
        shapes=shapes,
        out_shape=(nrows, ncols),
        transform=transform,
        fill=0,
        dtype=np.uint8
    )
    
    return raster


def create_overlap_heatmap(gdfs, bounds, resolution, nrows, ncols):
    """Create overlap heatmap by summing all rasterized extents."""
    print("\nRasterizing extents...")
    
    # Initialize accumulator
    overlap = np.zeros((nrows, ncols), dtype=np.uint16)
    
    # Rasterize and sum each extent
    for i, gdf in enumerate(gdfs, 1):
        print(f"  Processing extent {i}/{len(gdfs)}")
        print(f"    Geometry count: {len(gdf)}")
        print(f"    Geometry bounds: {gdf.total_bounds}")
        raster = rasterize_extent(gdf, bounds, resolution, nrows, ncols)
        raster_sum = raster.sum()
        print(f"    Raster pixels set: {raster_sum}")
        overlap += raster
    
    print(f"Overlap range: {overlap.min()} to {overlap.max()}")
    
    return overlap


def save_raster(overlap, bounds, crs, resolution, nrows, ncols, output_path):
    """Save the overlap raster as a GeoTIFF file."""
    print("\nSaving raster as GeoTIFF...")
    
    minx, miny, maxx, maxy = bounds
    
    # Create transform
    transform = from_bounds(minx, miny, maxx, maxy, ncols, nrows)
    
    # Write GeoTIFF
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=nrows,
        width=ncols,
        count=1,
        dtype=overlap.dtype,
        crs=crs,
        transform=transform,
        compress='lzw'  # Compress to save space
    ) as dst:
        dst.write(overlap, 1)
    
    print(f"GeoTIFF saved to: {output_path}")


def plot_overlap(overlap, bounds, crs, output_path, location_name):
    """Create and save the overlap heatmap figure."""
    print("\nCreating visualization...")
    
    # Create custom colormap: white (0) -> blue (low) -> red (high)
    colors = ['white', '#deebf7', '#9ecae1', '#4292c6', '#08519c', '#08306b']
    n_bins = overlap.max() + 1
    cmap = LinearSegmentedColormap.from_list('overlap', colors, N=n_bins)
    
    # Create figure
    fig, ax = plt.subplots(figsize=(12, 10))
    
    minx, miny, maxx, maxy = bounds
    
    # Plot overlap
    im = ax.imshow(
        overlap,
        extent=[minx, maxx, miny, maxy],
        origin='upper',
        cmap=cmap,
        vmin=0,
        vmax=overlap.max(),
        aspect='auto'
    )
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, label='Number of simulations with ice coverage')
    cbar.set_ticks(np.arange(0, overlap.max() + 1))
    
    # Labels and title
    ax.set_xlabel('X coordinate')
    ax.set_ylabel('Y coordinate')
    ax.set_title(f'Ice Extent Overlap - {location_name}\n({len(overlap[overlap > 0])} simulations)', 
                 fontsize=14, fontweight='bold')
    
    # Add grid
    ax.grid(True, alpha=0.3, linestyle='--')
    
    # Add text with CRS info
    ax.text(0.02, 0.02, f'CRS: {crs}', 
            transform=ax.transAxes, 
            fontsize=8, 
            verticalalignment='bottom',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    plt.tight_layout()
    
    # Save figure
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Figure saved to: {output_path}")
    
    plt.close()

if __name__ == "__main__":
    main()
