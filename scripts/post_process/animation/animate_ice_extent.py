#!/usr/bin/env python3
"""
Ice Extent Time Series Animator

Animates ice extent shapefiles over time for glacier evolution visualization.
Each timestep shows the median ice extent with a background map and year display.

Usage:
    python animate_ice_extent.py -i /path/to/median_extent_ensembles/location_folder -o output_animation.gif

Example:
    python animate_ice_extent.py -i D:/median_extent_ensembles/pyrenees_500m_full_calibration_ensemble_threshold_0.50 -o pyrenees_animation.gif

Examples:
  # Default settings (25 FPS, 1024x576, 16:9, auto-detect max extent)
  python animate_ice_extent.py -i /path/to/location/folder -o animation.mp4

  # Faster processing with known max extent year
  python animate_ice_extent.py -i /path/to/folder -o animation.mp4 --max-extent-year -120000

  # 4:3 aspect ratio with square pixels
  python animate_ice_extent.py -i /path/to/folder -o animation.mp4 --resolution 768x576 --aspect-ratio 4:3

  # MPEG format for broadcast
  python animate_ice_extent.py -i /path/to/folder -o animation.mpg --resolution 720x576

  # Animation plays from oldest (largest ice extent) to newest (year 2000)

Dependencies:
- geopandas
- matplotlib
- numpy
- shapely
- contextily (for background maps)
- ffmpeg-python (for video creation)
"""

import os
import sys
import glob
import argparse
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import geopandas as gpd
import contextily as ctx
from pathlib import Path
from shapely.geometry import box

# Add parent directory to path for utils import
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from utils import convert_year_to_timestep, set_name_with_timestep_format

def timestep_to_year(timestep):
    """
    Convert timestep back to year for display purposes.
    Reverse of convert_year_to_timestep function.
    """
    present_year = 2000
    years_ago = timestep * 10
    year = present_year - years_ago
    return int(year)

def get_shapefile_list(input_folder, reverse=True):
    """
    Get all ICE*.shp files in the folder and sort by timestep.
    
    Args:
        input_folder: Path to folder containing shapefiles
        reverse: If True, sort from oldest (largest timestep) to newest (smallest timestep)
    
    Returns:
        list: Sorted list of (timestep, filepath) tuples
    """
    pattern = os.path.join(input_folder, "ICE*.shp")
    shapefiles = glob.glob(pattern)
    
    if not shapefiles:
        raise FileNotFoundError(f"No ICE*.shp files found in {input_folder}")
    
    # Extract timestep from filename and sort
    timestep_files = []
    for filepath in shapefiles:
        filename = os.path.basename(filepath)
        timestep_str = filename[3:8]  # Extract digits from ICE#####.shp
        timestep = int(timestep_str)
        timestep_files.append((timestep, filepath))
    
    # Sort by timestep (reverse=True means oldest to newest, i.e., large timestep to small)
    timestep_files.sort(key=lambda x: x[0], reverse=reverse)
    
    return timestep_files

def setup_map_extent(shapefiles, max_extent_year=None):
    """
    Determine the map extent by combining all shapefile bounds or using a specific year.
    
    Args:
        shapefiles: List of (timestep, filepath) tuples
        max_extent_year: Optional year of maximum extent (for faster processing)
    
    Returns:
        tuple: (minx, miny, maxx, maxy) bounds
    """
    all_bounds = []
    
    if max_extent_year is not None:
        # Convert year to timestep and find that specific file
        max_timestep = convert_year_to_timestep(max_extent_year)
        max_filename = set_name_with_timestep_format(max_timestep) + ".shp"
        
        # Find the file with maximum extent
        max_filepath = None
        for timestep, filepath in shapefiles:
            if os.path.basename(filepath) == max_filename:
                max_filepath = filepath
                break
        
        if max_filepath:
            print(f"Using specified maximum extent year {max_extent_year} (timestep {max_timestep})")
            try:
                gdf = gpd.read_file(max_filepath)
                if not gdf.empty:
                    bounds = gdf.total_bounds
                    all_bounds.append(bounds)
            except Exception as e:
                print(f"Warning: Could not read max extent file {max_filepath}: {e}")
                print("Falling back to checking all files...")
                max_extent_year = None  # Fall back to checking all files
    
    if max_extent_year is None:
        # Check all shapefiles to find maximum bounds
        print("Analyzing all shapefiles to determine maximum extent...")
        for timestep, filepath in shapefiles:
            try:
                gdf = gpd.read_file(filepath)
                if not gdf.empty:
                    bounds = gdf.total_bounds
                    all_bounds.append(bounds)
            except Exception as e:
                print(f"Warning: Could not read {filepath}: {e}")
                continue
    
    if not all_bounds:
        raise ValueError("No valid shapefiles found for determining extent")
    
    # Combine all bounds to get maximum extent
    all_bounds = np.array(all_bounds)
    minx = np.min(all_bounds[:, 0])
    miny = np.min(all_bounds[:, 1])
    maxx = np.max(all_bounds[:, 2])
    maxy = np.max(all_bounds[:, 3])
    
    # Add some padding (5% of the range)
    x_range = maxx - minx
    y_range = maxy - miny
    padding_x = x_range * 0.05
    padding_y = y_range * 0.05
    
    print(f"Map extent determined: {minx:.2f}, {miny:.2f}, {maxx:.2f}, {maxy:.2f}")
    return (minx - padding_x, miny - padding_y, maxx + padding_x, maxy + padding_y)

def create_animation(input_folder, output_file, fps=25, resolution='1024x576', aspect_ratio='16:9', max_extent_year=None):
    """
    Create animated video of ice extent evolution with broadcast specifications.
    Animation plays in reverse chronological order (oldest to newest, ending at year 2000).
    
    Args:
        input_folder: Path to folder containing ICE*.shp files
        output_file: Output animation filename (.mp4, .mpg, .flv)
        fps: Frames per second (default: 25 for broadcast standard)
        resolution: Video resolution (default: '1024x576' for 16:9 square pixel)
        aspect_ratio: Aspect ratio ('16:9' or '4:3')
        max_extent_year: Optional year of maximum ice extent (for constant frame size)
    """
    print(f"Processing shapefiles in: {input_folder}")
    
    # Get sorted list of shapefiles (reverse=True for oldest to newest)
    shapefiles = get_shapefile_list(input_folder, reverse=True)
    print(f"Found {len(shapefiles)} timesteps to animate (oldest to newest)")
    
    if len(shapefiles) == 0:
        raise ValueError("No valid shapefiles found")
    
    # Print animation timeline info
    oldest_year = timestep_to_year(shapefiles[0][0])
    newest_year = timestep_to_year(shapefiles[-1][0])
    print(f"Animation timeline: {oldest_year} → {newest_year}")
    
    # Setup map extent (constant throughout animation)
    map_bounds = setup_map_extent(shapefiles, max_extent_year)
    print(f"Fixed map bounds: {map_bounds}")
    
    # Parse resolution and calculate figure size
    width_px, height_px = map(int, resolution.split('x'))
    
    # Calculate figure size in inches for matplotlib (assuming 100 DPI)
    dpi = 100
    figsize = (width_px / dpi, height_px / dpi)
    
    # Setup figure with exact broadcast specifications
    fig, ax = plt.subplots(1, 1, figsize=figsize, dpi=dpi)
    fig.subplots_adjust(left=0, right=1, top=0.95, bottom=0.05)  # Minimize margins
    
    ax.set_xlim(map_bounds[0], map_bounds[2])
    ax.set_ylim(map_bounds[1], map_bounds[3])
    
    # Remove axes for cleaner look
    ax.set_xticks([])
    ax.set_yticks([])
    
    # Add title with location name
    location_name = os.path.basename(input_folder).replace('_', ' ').title()
    fig.suptitle(f'Ice Extent Evolution - {location_name}', fontsize=16, fontweight='bold')
    
    # Convert map bounds to Web Mercator for consistent background
    if map_bounds:
        bounds_geom = box(map_bounds[0], map_bounds[1], map_bounds[2], map_bounds[3])
        bounds_gdf = gpd.GeoDataFrame(geometry=[bounds_geom], crs='EPSG:4326')
        bounds_wm = bounds_gdf.to_crs(epsg=3857).total_bounds
        fixed_bounds_wm = bounds_wm
    else:
        fixed_bounds_wm = None

    def animate_frame(frame_idx):
        """Animation function for each frame with constant bounds."""
        ax.clear()
        
        timestep, filepath = shapefiles[frame_idx]
        year = timestep_to_year(timestep)
        
        try:
            # Read shapefile
            gdf = gpd.read_file(filepath)
            
            # Ensure CRS is set for background map
            if gdf.crs is None:
                gdf = gdf.set_crs('EPSG:4326')  # Assume WGS84 if no CRS
            
            # Use fixed bounds in Web Mercator
            if fixed_bounds_wm is not None:
                ax.set_xlim(fixed_bounds_wm[0], fixed_bounds_wm[2])
                ax.set_ylim(fixed_bounds_wm[1], fixed_bounds_wm[3])
                
                # Add background map with fixed bounds
                try:
                    ctx.add_basemap(ax, crs='EPSG:3857', source=ctx.providers.OpenTopoMap, alpha=0.7)
                except:
                    # Fallback to simpler basemap if OpenTopoMap fails
                    try:
                        ctx.add_basemap(ax, crs='EPSG:3857', source=ctx.providers.OpenStreetMap.Mapnik, alpha=0.5)
                    except:
                        print(f"Warning: Could not add background map for frame {frame_idx}")
                
                # Reproject ice extent to Web Mercator for plotting
                if not gdf.empty:
                    gdf_web_mercator = gdf.to_crs(epsg=3857)
                    gdf_web_mercator.plot(ax=ax, color='lightblue', edgecolor='blue', alpha=0.8, linewidth=0.5)
            else:
                # Fallback to original bounds if fixed bounds not available
                ax.set_xlim(map_bounds[0], map_bounds[2])
                ax.set_ylim(map_bounds[1], map_bounds[3])
                if not gdf.empty:
                    gdf.plot(ax=ax, color='lightblue', edgecolor='blue', alpha=0.8, linewidth=0.5)
            
            ax.set_xticks([])
            ax.set_yticks([])
            
            # Add year display
            ax.text(0.02, 0.98, f'Year: {year:,} CE' if year > 0 else f'Year: {abs(year):,} BCE', 
                   transform=ax.transAxes, fontsize=14, fontweight='bold',
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                   verticalalignment='top')
            
            # Add timestep info
            ax.text(0.02, 0.02, f'Timestep: {timestep}', 
                   transform=ax.transAxes, fontsize=10,
                   bbox=dict(boxstyle='round', facecolor='white', alpha=0.8),
                   verticalalignment='bottom')
            
        except Exception as e:
            print(f"Warning: Could not process frame {frame_idx} (timestep {timestep}): {e}")
            # Show empty frame with error message
            ax.text(0.5, 0.5, f'Error loading timestep {timestep}', 
                   transform=ax.transAxes, ha='center', va='center',
                   fontsize=12, color='red')
        
        ax.set_aspect('equal')
        plt.tight_layout()
    
    # Create animation
    print(f"Creating animation at {fps} FPS with resolution {resolution}...")
    anim = animation.FuncAnimation(fig, animate_frame, frames=len(shapefiles), 
                                 interval=1000//fps, repeat=True, blit=False)
    
    # Save animation with broadcast specifications
    print(f"Saving animation to: {output_file}")
    file_ext = output_file.lower().split('.')[-1]
    
    # Video codec and bitrate settings for broadcast quality
    if file_ext in ['mp4', 'mpg', 'mpeg']:
        # H.264 codec for MP4, MPEG-2 for MPG
        codec = 'h264' if file_ext == 'mp4' else 'mpeg2video'
        bitrate = min(8000, max(2000, len(shapefiles) * 200))  # Adaptive bitrate, max 2GB consideration
        
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi, 
                 codec=codec, bitrate=bitrate,
                 extra_args=['-pix_fmt', 'yuv420p'])  # Broadcast compatible pixel format
                 
    elif file_ext == 'flv':
        # Flash Video format
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi,
                 codec='flv', bitrate=3000,
                 extra_args=['-pix_fmt', 'yuv420p'])
                 
    else:
        # Default to MP4 H.264
        if not output_file.endswith('.mp4'):
            output_file += '.mp4'
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi,
                 codec='h264', bitrate=4000,
                 extra_args=['-pix_fmt', 'yuv420p'])
    
    plt.close()
    print(f"Animation saved successfully: {output_file}")

def main():
    parser = argparse.ArgumentParser(description='Animate ice extent time series from shapefiles with broadcast specifications')
    parser.add_argument('-i', '--input', required=True,
                       help='Input folder containing ICE*.shp files')
    parser.add_argument('-o', '--output', required=True,
                       help='Output animation file (.mp4, .mpg, .flv)')
    parser.add_argument('--fps', type=int, default=25,
                       help='Frames per second (default: 25 for broadcast standard)')
    parser.add_argument('--resolution', default='1024x576',
                       choices=['720x576', '1024x576', '768x576'],
                       help='Video resolution (default: 1024x576 for 16:9 square pixel)')
    parser.add_argument('--aspect-ratio', default='16:9',
                       choices=['16:9', '4:3'],
                       help='Aspect ratio (default: 16:9)')
    parser.add_argument('--max-extent-year', type=int, default=-27200,
                       help='Year of maximum ice extent for constant frame size (default: -27200)')
    
    args = parser.parse_args()
    
    # Validate input folder
    if not os.path.exists(args.input):
        print(f"Error: Input folder does not exist: {args.input}")
        sys.exit(1)
    
    # Validate resolution for aspect ratio
    if args.aspect_ratio == '16:9' and args.resolution not in ['720x576', '1024x576']:
        print("Warning: For 16:9 aspect ratio, recommended resolutions are 720x576 or 1024x576")
    elif args.aspect_ratio == '4:3' and args.resolution not in ['720x576', '768x576']:
        print("Warning: For 4:3 aspect ratio, recommended resolutions are 720x576 or 768x576")
    
    # Create output directory if needed
    output_dir = os.path.dirname(args.output)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print(f"Animation specifications:")
    print(f"  Resolution: {args.resolution}")
    print(f"  Aspect ratio: {args.aspect_ratio}")
    print(f"  Frame rate: {args.fps} FPS")
    print(f"  Output format: {args.output.split('.')[-1].upper()}")
    print(f"  Timeline: Oldest → Newest (ending at year 2000)")
    print(f"  Max extent year: {args.max_extent_year} (for constant frame size)")
    
    try:
        create_animation(args.input, args.output, args.fps, args.resolution, args.aspect_ratio, args.max_extent_year)
    except Exception as e:
        print(f"Error creating animation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
