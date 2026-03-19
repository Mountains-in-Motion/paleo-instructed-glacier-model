#!/usr/bin/env python3
"""
Ice Extent Time Series Animator - Mount Kenya and Kilimanjaro Version

Specialized version for animating Mount Kenya and Kilimanjaro ice extents
using dual square panels to focus on each mountain separately.

Usage:
    python animate_ice_extent_kenya_kilimanjaro.py -o output_animation.mp4

Examples:
  # Default settings (25 FPS, 1024x576, 16:9, auto-detect max extent)
  python animate_ice_extent_kenya_kilimanjaro.py -o animation.mp4

  # Test mode (80-70 ka time range)
  python animate_ice_extent_kenya_kilimanjaro.py -o test.mp4 --test
"""

import os
import sys
import glob
import argparse
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch
import geopandas as gpd
import contextily as ctx
from pathlib import Path
from shapely.geometry import box, Point

# Add parent directory to path for utils import
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from utils import convert_year_to_timestep, set_name_with_timestep_format

# ================================
# CONFIGURATION FOR MOUNT KENYA AND KILIMANJARO
# ================================
ANIMATION_CONFIG = {
    # Mount Kenya and Kilimanjaro specific configuration
    'shapefile_input_folder': '~/internal/median_extent_ensembles_top8/mount_kenya_and_kilimanjaro_500m_full_calibration_ensemble_threshold_0.50/',
    'simulation_ensemble_path': '~/external/saga_results/mount_kenya_and_kilimanjaro_500m_full_calibration_ensemble/',
    'validation_data_path': '../../validation/mount_kenya_and_kilimanjaro_500m_with_original_paf_calibration_rankings/mount_kenya_and_kilimanjaro_500m_with_original_paf_calibration_parameters_ranked.csv',

    # Panel layout 
    'layout': {
        'extent_height_ratio': 0.20,
        'bottom_margin': 0.05,
        'extent_width_ratio': 0.85,
        'center_extent_plot': True,
        'horizontal_shift': 0.00
    },

    # Inset map settings
    'inset_map': {
        'enabled': True,
        'position': {
            'left': 0.395,
            'bottom': 0.4,
            'width': 0.20,
            'height': 0.15
        },
        'style': {
            'show_title': False,
            'border_width': 1,
            'study_area_color': 'red',
            'study_area_alpha': 0.3,
            'panel_1_color': 'blue',     # Color for Mount Kenya panel box
            'panel_2_color': 'orange',   # Color for Kilimanjaro panel box
            'panel_alpha': 0.4,          # Transparency for panel boxes
            'panel_linewidth': 2         # Line width for panel boxes
        },
        'zoom_scale': 2.0,  # Zoom level for overview map (>1 = zoomed out, <1 = zoomed in)
    },

    # Dual-panel settings for Mount Kenya and Kilimanjaro
    'dual_panel': {
        'enabled': True,
        'panel_1': {
            'position_x': 0.10,     # Left panel position (5% from left edge)
            'position_y': 0.35,     # Bottom position (35% from bottom)
            'panel_size': 0.60,     # Square panel size (40% of figure)
            'zoom_offset_x': 1.0,   # No horizontal shift
            'zoom_offset_y': 0.2,   # No vertical shift (focus on Mount Kenya area)
            'zoom_scale': 0.8,      # 80% zoom level
            'title': 'Mount Kenya',
            'title_offset_x': -0.5,  # Horizontal title offset (-1 to 1, relative to panel center)
            'title_offset_y': -0.8,  # Vertical title offset (-1 to 1, relative to default position)
            'north_arrow_x': 0.9,   # North arrow horizontal position (0-1, panel coordinates)
            'north_arrow_y': 0.85,   # North arrow vertical position (0-1, panel coordinates)
        },
        'panel_2': {
            'position_x': 0.55,     # Right panel position (55% from left edge)
            'position_y': 0.35,     # Same bottom position
            'panel_size': 0.60,     # Same size as panel 1
            'zoom_offset_x': -0.8,   # No horizontal shift
            'zoom_offset_y': 0.2,   # No vertical shift (focus on Kilimanjaro area)
            'zoom_scale': 1.9,      # Same zoom level
            'title': 'Mount Kilimanjaro',
            'title_offset_x': -0.4,  # Horizontal title offset (-1 to 1, relative to panel center)
            'title_offset_y': -0.8,  # Vertical title offset (-1 to 1, relative to default position)
            'north_arrow_x': 0.9,   # North arrow horizontal position (0-1, panel coordinates)
            'north_arrow_y': 0.85,   # North arrow vertical position (0-1, panel coordinates)
        },
        'title_fontsize': 12,
        'title_position': 'top',    # Global title position ('top', 'bottom')
        'title_color': 'black',
        'title_background': False,
        'title_padding': 0.05,      # Distance from panel edge (0-1, panel coordinates)
    },

    # Year label settings
    'year_label': {
        'position': {
            'x': 0.25,
            'y': 0.31,
            'ha': 'center',
            'va': 'top'
        },
        'style': {
            'fontsize': 12,
            'fontweight': 'bold',
            'color': 'black',
            'background_color': 'white',
            'background_alpha': 0.8,
            'box_style': 'round'
        }
    },

    # Extent plot settings
    'extent_plot': {
        'top_N': 8,
        'show_median': True,
        'show_range': True,
        'colors': {
            'range': 'lightgrey',
            'median': '#000000',
            'time_tracker': 'red'
        },
        'alpha': {
            'range': 0.7,
            'time_tracker': 0.8
        },
        'linewidth': {
            'median': 2,
            'time_tracker': 2
        }
    },

    # Colors
    'animation_colors': {
        'ice_interior': 'turquoise',
        'ice_rim': 'navy'
    },
}

def timestep_to_year(timestep):
    """Convert timestep back to year for display purposes."""
    present_year = 2000
    years_ago = timestep * 10
    year = present_year - years_ago
    return int(year)

def add_north_arrow(ax, x=0.95, y=0.85, arrow_length=0.05, arrow_width=0.02):
    """Add a north arrow to the map."""
    arrow = FancyArrowPatch((x, y), (x, y + arrow_length),
                           transform=ax.transAxes,
                           arrowstyle='->', 
                           mutation_scale=20,
                           color='black',
                           linewidth=2,
                           zorder=1000)
    ax.add_patch(arrow)
    
    ax.text(x, y + arrow_length + 0.01, 'N', 
           transform=ax.transAxes, 
           ha='center', va='bottom',
           fontsize=12, fontweight='bold',
           zorder=1000)

def determine_region_from_bounds(bounds):
    """Determine the geographic region based on map bounds for inset map context."""
    minx, miny, maxx, maxy = bounds
    center_lon = (minx + maxx) / 2
    center_lat = (miny + maxy) / 2
    
    # East Africa region for Kenya/Kilimanjaro
    return {
        'name': 'East Africa',
        'extent': [25, 50, -15, 15],
        'center': [center_lon, center_lat]
    }

def add_inset_map(fig, main_ax, bounds_wgs84, panel_bounds_list=None):
    """Add an inset map showing regional context with configurable zoom and dual panel boxes."""
    inset_config = ANIMATION_CONFIG['inset_map']
    if not inset_config['enabled']:
        return None
        
    pos_config = inset_config['position']
    position = (pos_config['left'], pos_config['bottom'], 
                pos_config['width'], pos_config['height'])
    
    style_config = inset_config['style']
    zoom_scale = inset_config.get('zoom_scale', 1.0)
    
    try:
        region_info = determine_region_from_bounds(bounds_wgs84)
        inset_ax = fig.add_axes(position)
        
        # Apply zoom to the extent
        base_extent = region_info['extent']
        center_lon = (base_extent[0] + base_extent[1]) / 2
        center_lat = (base_extent[2] + base_extent[3]) / 2
        
        width = (base_extent[1] - base_extent[0]) * zoom_scale
        height = (base_extent[3] - base_extent[2]) * zoom_scale
        
        extent = [
            center_lon - width/2,   # west
            center_lon + width/2,   # east  
            center_lat - height/2,  # south
            center_lat + height/2   # north
        ]
        
        inset_ax.set_xlim(extent[0], extent[1])
        inset_ax.set_ylim(extent[2], extent[3])
        
        try:
            inset_bounds_geom = box(extent[0], extent[2], extent[1], extent[3])
            inset_gdf = gpd.GeoDataFrame(geometry=[inset_bounds_geom], crs='EPSG:4326')
            inset_bounds_wm = inset_gdf.to_crs(epsg=3857).total_bounds
            
            inset_ax.set_xlim(inset_bounds_wm[0], inset_bounds_wm[2])
            inset_ax.set_ylim(inset_bounds_wm[1], inset_bounds_wm[3])
            
            try:
                ctx.add_basemap(inset_ax, crs='EPSG:3857', 
                               source=ctx.providers.Esri.WorldPhysical, 
                               alpha=0.8, attribution='')
            except:
                ctx.add_basemap(inset_ax, crs='EPSG:3857', 
                               source=ctx.providers.OpenStreetMap.Mapnik, 
                               alpha=0.7, attribution='')
            
            # Show panel boxes if dual-panel mode, otherwise show single study area
            dual_panel_config = ANIMATION_CONFIG.get('dual_panel', {})
            if dual_panel_config.get('enabled', False) and panel_bounds_list:
                # Show two separate panel boxes
                panel_colors = [style_config.get('panel_1_color', 'blue'), 
                               style_config.get('panel_2_color', 'orange')]
                panel_alpha = style_config.get('panel_alpha', 0.4)
                panel_linewidth = style_config.get('panel_linewidth', 2)
                
                for i, panel_bounds in enumerate(panel_bounds_list):
                    panel_geom = box(panel_bounds[0], panel_bounds[1], 
                                   panel_bounds[2], panel_bounds[3])
                    panel_gdf = gpd.GeoDataFrame(geometry=[panel_geom], crs='EPSG:4326')
                    panel_wm = panel_gdf.to_crs(epsg=3857)
                    
                    color = panel_colors[i % len(panel_colors)]
                    panel_wm.boundary.plot(ax=inset_ax, color=color, 
                                         linewidth=panel_linewidth, zorder=1000)
                    panel_wm.plot(ax=inset_ax, color=color, alpha=panel_alpha, zorder=999)
            else:
                # Show single study area box (fallback)
                study_geom = box(bounds_wgs84[0], bounds_wgs84[1], 
                               bounds_wgs84[2], bounds_wgs84[3])
                study_gdf = gpd.GeoDataFrame(geometry=[study_geom], crs='EPSG:4326')
                study_wm = study_gdf.to_crs(epsg=3857)
                
                study_color = style_config['study_area_color']
                study_alpha = style_config['study_area_alpha']
                study_wm.boundary.plot(ax=inset_ax, color=study_color, linewidth=2, zorder=1000)
                study_wm.plot(ax=inset_ax, color=study_color, alpha=study_alpha, zorder=999)
            
        except Exception as e:
            inset_ax.set_xlim(extent[0], extent[1])
            inset_ax.set_ylim(extent[2], extent[3])
            
            # Fallback to simple rectangles
            dual_panel_config = ANIMATION_CONFIG.get('dual_panel', {})
            if dual_panel_config.get('enabled', False) and panel_bounds_list:
                # Show two separate panel rectangles
                panel_colors = [style_config.get('panel_1_color', 'blue'), 
                               style_config.get('panel_2_color', 'orange')]
                panel_alpha = style_config.get('panel_alpha', 0.4)
                panel_linewidth = style_config.get('panel_linewidth', 2)
                
                for i, panel_bounds in enumerate(panel_bounds_list):
                    color = panel_colors[i % len(panel_colors)]
                    panel_rect = mpatches.Rectangle(
                        (panel_bounds[0], panel_bounds[1]),
                        panel_bounds[2] - panel_bounds[0],
                        panel_bounds[3] - panel_bounds[1],
                        linewidth=panel_linewidth, edgecolor=color, 
                        facecolor=color, alpha=panel_alpha
                    )
                    inset_ax.add_patch(panel_rect)
            else:
                # Show single study area rectangle (fallback)
                study_color = style_config['study_area_color']
                study_alpha = style_config['study_area_alpha']
                study_rect = mpatches.Rectangle(
                    (bounds_wgs84[0], bounds_wgs84[1]),
                    bounds_wgs84[2] - bounds_wgs84[0],
                    bounds_wgs84[3] - bounds_wgs84[1],
                    linewidth=2, edgecolor=study_color, facecolor=study_color, alpha=study_alpha
                )
                inset_ax.add_patch(study_rect)
        
        inset_ax.set_xticks([])
        inset_ax.set_yticks([])
        
        if style_config['show_title']:
            inset_ax.set_title(region_info['name'], fontsize=10, pad=5)
        
        border_width = style_config['border_width']
        for spine in inset_ax.spines.values():
            spine.set_edgecolor('black')
            spine.set_linewidth(border_width)
        
        return inset_ax
        
    except Exception as e:
        print(f"Warning: Could not create inset map: {e}")
        return None

def get_top_N_simulation_numbers_list(validation_path, N):
    """Get top N simulation numbers from validation CSV."""
    validation_data = pd.read_csv(validation_path)
    simulation_number_column = validation_data["Simulation"].tolist()
    top_N_simulation_numbers = simulation_number_column[0:N]
    return top_N_simulation_numbers

def find_simulation_csv_files(simulation_numbers, simulation_ensemble_path):
    """Find glacier_extent_and_volume.csv files for each simulation number."""
    base_path = Path(simulation_ensemble_path).expanduser()
    csv_files = []
    
    all_csvs = list(base_path.glob("**/glacier_extent_and_volume.csv"))
    
    for num in simulation_numbers:
        matches = [f for f in all_csvs if re.search(rf"_{num}\b", str(f))]
        if matches:
            csv_files.append(matches[0])
        else:
            print(f"Warning: No CSV file found for simulation {num}")
    
    return csv_files

def resort_data_per_time_step(csv_files, column_name):
    """Restructure data by combining specified column from all simulation CSV files."""
    if not csv_files:
        raise ValueError("No CSV files provided")
    
    first_df = pd.read_csv(csv_files[0])
    time_values = first_df['time'].values
    
    combined = pd.concat(
        [pd.read_csv(file)[column_name].reset_index(drop=True) for file in csv_files],
        axis=1,
        keys=[str(f).split('/')[-1] for f in csv_files]
    )
    
    combined.index = time_values
    return combined, time_values

def calculate_extent_stats(combined_df, time_values, start_year, end_year):
    """Calculate min, max, median statistics for each time step."""
    stats_data = []
    
    print(f"Calculating extent stats for year range: {start_year} to {end_year}")
    print(f"Available data years: {time_values.min()} to {time_values.max()}")
    
    for i, year in enumerate(time_values):
        if start_year <= year <= end_year:
            row_values = combined_df.iloc[i].values
            stats = {
                'year': year,
                'min': row_values.min(),
                'max': row_values.max(),
                'median': pd.Series(row_values).median(),
                'mean': row_values.mean(),
                'std': row_values.std()
            }
            stats_data.append(stats)
    
    df = pd.DataFrame(stats_data)
    print(f"Extent statistics calculated for {len(df)} time steps")
    return df

def get_shapefile_list(input_folder, reverse=True):
    """Get all ICE*.shp files in the folder and sort by timestep."""
    pattern = os.path.join(input_folder, "ICE*.shp")
    shapefiles = glob.glob(pattern)
    
    if not shapefiles:
        raise FileNotFoundError(f"No ICE*.shp files found in {input_folder}")
    
    timestep_files = []
    for filepath in shapefiles:
        filename = os.path.basename(filepath)
        timestep_str = filename[3:8]
        timestep = int(timestep_str)
        timestep_files.append((timestep, filepath))
    
    timestep_files.sort(key=lambda x: x[0], reverse=reverse)
    return timestep_files

def setup_map_extent(shapefiles, max_extent_year=None):
    """Determine the map extent by combining all shapefile bounds or using a specific year."""
    all_bounds = []
    
    if max_extent_year is not None:
        max_timestep = convert_year_to_timestep(max_extent_year)
        max_filename = set_name_with_timestep_format(max_timestep) + ".shp"
        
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
                max_extent_year = None
    
    if max_extent_year is None:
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
    
    all_bounds = np.array(all_bounds)
    minx = np.min(all_bounds[:, 0])
    miny = np.min(all_bounds[:, 1])
    maxx = np.max(all_bounds[:, 2])
    maxy = np.max(all_bounds[:, 3])
    
    x_range = maxx - minx
    y_range = maxy - miny
    padding_x = x_range * 0.05
    padding_y = y_range * 0.05
    
    print(f"Map extent determined: {minx:.2f}, {miny:.2f}, {maxx:.2f}, {maxy:.2f}")
    return (minx - padding_x, miny - padding_y, maxx + padding_x, maxy + padding_y)

def load_extent_time_series():
    """Load extent time series data from ensemble simulations."""
    try:
        validation_path = Path(ANIMATION_CONFIG['validation_data_path']).resolve()
        simulation_numbers = get_top_N_simulation_numbers_list(
            validation_path, 
            ANIMATION_CONFIG['extent_plot']['top_N']
        )
        print(f"Loading extent data for top {len(simulation_numbers)} simulations: {simulation_numbers}")
        
        csv_files = find_simulation_csv_files(
            simulation_numbers, 
            ANIMATION_CONFIG['simulation_ensemble_path']
        )
        print(f"Found {len(csv_files)} CSV files for extent data")
        
        combined_extent, time_values = resort_data_per_time_step(csv_files, "extent")
        
        start_year = int(time_values.min())
        end_year = int(time_values.max())
        extent_stats = calculate_extent_stats(combined_extent, time_values, start_year, end_year)
        
        return extent_stats, time_values
    
    except Exception as e:
        print(f"Warning: Could not load extent time series data: {e}")
        print("Animation will proceed without extent plot")
        return None, None

def create_animation(input_folder, output_file, fps=25, resolution='1024x576', aspect_ratio='16:9', max_extent_year=None, test_mode=False):
    """Create animated video of ice extent evolution with dual square panels."""
    print(f"Processing shapefiles in: {input_folder}")
    
    # Load extent time series data
    extent_stats, extent_time_values = load_extent_time_series()
    
    # Get sorted list of shapefiles (reverse=True for oldest to newest)
    all_shapefiles = get_shapefile_list(input_folder, reverse=True)
    
    # Setup map extent using ALL shapefiles (before filtering for test mode)
    map_bounds = setup_map_extent(all_shapefiles, max_extent_year)
    
    # Filter for test mode (80 ka to 70 ka = timesteps 8200 to 7200)
    if test_mode:
        test_timesteps = []
        for timestep, filepath in all_shapefiles:
            if 7200 <= timestep <= 7500:  # 70 ka to 80 ka in timesteps
                test_timesteps.append((timestep, filepath))
        shapefiles = test_timesteps
        print(f"Test mode: Found {len(shapefiles)} timesteps between 80-70 ka")
    else:
        shapefiles = all_shapefiles
        print(f"Found {len(shapefiles)} timesteps to animate (oldest to newest)")
    
    if len(shapefiles) == 0:
        raise ValueError("No valid shapefiles found")
    
    # Print animation timeline info
    oldest_year = timestep_to_year(shapefiles[0][0])
    newest_year = timestep_to_year(shapefiles[-1][0])
    print(f"Animation timeline: {oldest_year} → {newest_year}")
    print(f"Fixed map bounds: {map_bounds}")
    
    # Parse resolution and calculate figure size
    width_px, height_px = map(int, resolution.split('x'))
    dpi = 100
    figsize = (width_px / dpi, height_px / dpi)
    
    # Create figure for dual-panel mode
    fig = plt.figure(figsize=figsize, dpi=dpi)
    
    # Get dual panel configuration
    dual_panel_config = ANIMATION_CONFIG['dual_panel']
    panel1_config = dual_panel_config['panel_1']
    panel2_config = dual_panel_config['panel_2']
    
    # Create square panels using proper aspect ratio calculation
    fig_width_inches, fig_height_inches = figsize
    fig_aspect_ratio = fig_width_inches / fig_height_inches
    
    # For square panels in a wide figure, we need to use a different approach
    # Make panels actually square by using physical dimensions
    panel1_size = panel1_config['panel_size']
    panel2_size = panel2_config['panel_size']
    
    # Calculate truly square panel dimensions
    # For a wide figure (aspect ratio > 1), we need width to be smaller than height in figure coordinates
    if fig_aspect_ratio > 1:
        # Figure is wider than tall, so panel height should be the size setting
        # and width should be smaller to account for the wide figure
        panel1_height = panel1_size
        panel1_width = panel1_size / fig_aspect_ratio
        
        panel2_height = panel2_size
        panel2_width = panel2_size / fig_aspect_ratio
    else:
        # Figure is taller than wide or square
        panel1_width = panel1_size
        panel1_height = panel1_size * fig_aspect_ratio
        
        panel2_width = panel2_size
        panel2_height = panel2_size * fig_aspect_ratio
    
    print(f"Debug: Figure size {figsize}, aspect ratio {fig_aspect_ratio:.2f}")
    print(f"Debug: Panel 1 dimensions {panel1_width:.3f} x {panel1_height:.3f} (WxH)")
    print(f"Debug: Panel 2 dimensions {panel2_width:.3f} x {panel2_height:.3f} (WxH)")
    print(f"Debug: Should be square when displayed!")
    
    # Create the actual panels
    ax_map1 = fig.add_axes([panel1_config['position_x'], panel1_config['position_y'], 
                           panel1_width, panel1_height])
    ax_map2 = fig.add_axes([panel2_config['position_x'], panel2_config['position_y'], 
                           panel2_width, panel2_height])
    
    # Force equal aspect ratio for truly square appearance
    ax_map1.set_aspect('equal', adjustable='box')
    ax_map2.set_aspect('equal', adjustable='box')
    
    # Store both axes for animation function
    ax_map = [ax_map1, ax_map2]
    
    # Add panel titles and colored borders
    title_fontsize = dual_panel_config['title_fontsize']
    title_position = dual_panel_config['title_position']
    title_color = dual_panel_config['title_color']
    title_background = dual_panel_config['title_background']
    
    # Get panel border colors from inset map config
    inset_config = ANIMATION_CONFIG['inset_map']
    style_config = inset_config['style']
    panel_colors = [style_config.get('panel_1_color', 'blue'), 
                   style_config.get('panel_2_color', 'orange')]
    panel_linewidth = style_config.get('panel_linewidth', 2)
    
    # Add colored borders to each panel
    for i, ax in enumerate([ax_map1, ax_map2]):
        color = panel_colors[i % len(panel_colors)]
        for spine in ax.spines.values():
            spine.set_edgecolor(color)
            spine.set_linewidth(panel_linewidth)
            spine.set_visible(True)
    
    # Get title positioning settings
    title_padding = dual_panel_config.get('title_padding', 0.05)
    
    for ax, panel_config in [(ax_map1, panel1_config), (ax_map2, panel2_config)]:
        if panel_config.get('title'):
            # Calculate base position
            if title_position == 'top':
                base_y = 1.0 + title_padding
                va = 'bottom'
            else:
                base_y = -title_padding
                va = 'top'
            
            # Apply individual panel offsets
            title_offset_x = panel_config.get('title_offset_x', 0.0)
            title_offset_y = panel_config.get('title_offset_y', 0.0)
            
            # Calculate final position
            x_pos = 0.5 + title_offset_x * 0.5  # Scale offset to reasonable range
            y_pos = base_y + title_offset_y * 0.2  # Scale vertical offset
            
            title_kwargs = {
                'transform': ax.transAxes, 
                'ha': 'center', 
                'va': va,
                'fontsize': title_fontsize, 
                'fontweight': 'bold',
                'color': title_color
            }
            
            if title_background:
                title_kwargs['bbox'] = dict(boxstyle='round,pad=0.5', 
                                           facecolor='white', alpha=0.9, edgecolor='gray')
            
            ax.text(x_pos, y_pos, panel_config['title'], **title_kwargs)
    
    # Setup extent plot if data is available
    if extent_stats is not None:
        layout_config = ANIMATION_CONFIG['layout']
        extent_width_ratio = layout_config.get('extent_width_ratio', 0.8)
        extent_width = 0.8 * extent_width_ratio
        extent_height = layout_config.get('extent_height_ratio', 0.2)
        
        # Center the extent plot at the bottom
        extent_left = (1.0 - extent_width) / 2
        extent_bottom = 0.05
        
        ax_extent = fig.add_axes([extent_left, extent_bottom, extent_width, extent_height])
        
        # Plot static extent range and median
        extent_config = ANIMATION_CONFIG['extent_plot']
        colors = extent_config['colors']
        alpha = extent_config['alpha']
        linewidth = extent_config['linewidth']
        
        if extent_config['show_range']:
            ax_extent.fill_between(extent_stats['year'], extent_stats['min'], extent_stats['max'], 
                                  alpha=alpha['range'], color=colors['range'], 
                                  edgecolor='none', label='Range (Min-Max)')
        
        if extent_config['show_median']:
            ax_extent.plot(extent_stats['year'], extent_stats['median'], 
                          color=colors['median'], linewidth=linewidth['median'], 
                          label='Median ice extent')
        
        ax_extent.set_xlabel('')
        ax_extent.set_ylabel('Extent (km²)')
        ax_extent.grid(True, alpha=0.3)
        ax_extent.tick_params(axis='y', which='major', pad=2)
        ax_extent.yaxis.set_label_coords(-0.1, 0.5)
        ax_extent.set_xlim(-130000, extent_stats['year'].max())
        
        def format_ka(x, pos):
            return f'{abs(x)/1000:.0f} ka' if x < 0 else f'{x/1000:.0f} ka'
        
        from matplotlib.ticker import FuncFormatter
        ax_extent.xaxis.set_major_formatter(FuncFormatter(format_ka))
        
        y_min, y_max = extent_stats['min'].min(), extent_stats['max'].max()
        y_range = y_max - y_min
        y_padding = y_range * 0.1
        ax_extent.set_ylim(y_min - y_padding, y_max + y_padding)
        
        time_tracker_line, = ax_extent.plot([], [], color=colors['time_tracker'], 
                                          linewidth=linewidth['time_tracker'], 
                                          alpha=alpha['time_tracker'])
    else:
        ax_extent = None
        time_tracker_line = None
    
    # Setup map panel bounds
    for ax in ax_map:
        ax.set_xlim(map_bounds[0], map_bounds[2])
        ax.set_ylim(map_bounds[1], map_bounds[3])
        ax.set_xticks([])
        ax.set_yticks([])
    
    # Convert map bounds to Web Mercator for consistent background
    if map_bounds:
        bounds_geom = box(map_bounds[0], map_bounds[1], map_bounds[2], map_bounds[3])
        bounds_gdf = gpd.GeoDataFrame(geometry=[bounds_geom], crs='EPSG:4326')
        fixed_bounds_wm = bounds_gdf.to_crs(epsg=3857).total_bounds
        
        # Calculate initial panel bounds for inset map display
        total_bounds = map_bounds
        x_range = total_bounds[2] - total_bounds[0]
        y_range = total_bounds[3] - total_bounds[1]
        
        # Use same mountain centers as in animation
        kenya_center_lat = -0.15
        kenya_center_lon = 37.1
        kilimanjaro_center_lat = -3.1
        kilimanjaro_center_lon = 37.3
        
        square_size = min(x_range, y_range) * 0.6
        mountain_centers = [(kenya_center_lon, kenya_center_lat), (kilimanjaro_center_lon, kilimanjaro_center_lat)]
        initial_panel_bounds = []
        
        for center_lon, center_lat in mountain_centers:
            zoom_scale = 0.8  # Default zoom scale
            actual_square_size = square_size * zoom_scale
            half_size = actual_square_size / 2
            
            panel_bounds = [
                center_lon - half_size,  # west
                center_lat - half_size,  # south  
                center_lon + half_size,  # east
                center_lat + half_size   # north
            ]
            initial_panel_bounds.append(panel_bounds)
        
        # Create inset map showing regional context with dual panel boxes
        inset_ax = add_inset_map(fig, ax_map[0], map_bounds, initial_panel_bounds)
    else:
        fixed_bounds_wm = None
        inset_ax = None

    def animate_frame(frame_idx):
        """Animation function for each frame."""
        timestep, filepath = shapefiles[frame_idx]
        year = timestep_to_year(timestep)
        
        try:
            # Read shapefile
            gdf = gpd.read_file(filepath)
            
            # Ensure CRS is set for background map
            if gdf.crs is None:
                gdf = gdf.set_crs('EPSG:4326')
            
            # Calculate SQUARE geographic bounds for each mountain
            total_bounds = map_bounds
            x_range = total_bounds[2] - total_bounds[0]
            y_range = total_bounds[3] - total_bounds[1]
            
            # Define mountain center points (approximate)
            # Mount Kenya: around 0°N, 37.1°E
            # Mount Kilimanjaro: around -3°S, 37.3°E
            
            kenya_center_lat = -0.15  # Approximate Mount Kenya latitude
            kenya_center_lon = 37.1   # Approximate Mount Kenya longitude
            
            kilimanjaro_center_lat = -3.1  # Approximate Kilimanjaro latitude  
            kilimanjaro_center_lon = 37.3  # Approximate Kilimanjaro longitude
            
            # Create SQUARE bounds around each mountain
            # Use the smaller of x_range or y_range to ensure squares fit
            square_size = min(x_range, y_range) * 0.6  # 60% of the smaller dimension
            
            panel_configs = [panel1_config, panel2_config]
            mountain_centers = [(kenya_center_lon, kenya_center_lat), (kilimanjaro_center_lon, kilimanjaro_center_lat)]
            mountain_names = ['Mount Kenya', 'Mount Kilimanjaro']
            
            panel_bounds_list = []
            
            for panel_config, (center_lon, center_lat), name in zip(panel_configs, mountain_centers, mountain_names):
                # Apply user offsets to the center point
                zoom_scale = panel_config.get('zoom_scale', 0.8)
                zoom_offset_x = panel_config.get('zoom_offset_x', 0.0) * square_size / 2
                zoom_offset_y = panel_config.get('zoom_offset_y', 0.0) * square_size / 2
                
                # Adjust square size based on zoom
                actual_square_size = square_size * zoom_scale
                
                # Calculate SQUARE bounds
                adjusted_center_lon = center_lon + zoom_offset_x
                adjusted_center_lat = center_lat + zoom_offset_y
                
                half_size = actual_square_size / 2
                
                panel_bounds = [
                    adjusted_center_lon - half_size,  # west
                    adjusted_center_lat - half_size,  # south  
                    adjusted_center_lon + half_size,  # east
                    adjusted_center_lat + half_size   # north
                ]
                
                panel_bounds_list.append(panel_bounds)
                
                # Debug output for this panel
                print(f"Debug {name}: Center ({center_lon:.3f}, {center_lat:.3f})")
                print(f"Debug {name}: Square size {actual_square_size:.3f} degrees")
                print(f"Debug {name}: SQUARE bounds {[f'{x:.3f}' for x in panel_bounds]}")
                print(f"Debug {name}: Width: {panel_bounds[2] - panel_bounds[0]:.3f}, Height: {panel_bounds[3] - panel_bounds[1]:.3f}")
            
            # Process each panel
            for panel_idx, (ax_panel, panel_bounds) in enumerate(zip(ax_map, panel_bounds_list)):
                # Clear panel
                ax_panel.clear()
                
                # Convert panel bounds to Web Mercator
                bounds_geom = box(panel_bounds[0], panel_bounds[1], panel_bounds[2], panel_bounds[3])
                bounds_gdf = gpd.GeoDataFrame(geometry=[bounds_geom], crs='EPSG:4326')
                panel_bounds_wm = bounds_gdf.to_crs(epsg=3857).total_bounds
                
                ax_panel.set_xlim(panel_bounds_wm[0], panel_bounds_wm[2])
                ax_panel.set_ylim(panel_bounds_wm[1], panel_bounds_wm[3])
                
                # Add background map
                try:
                    ctx.add_basemap(ax_panel, crs='EPSG:3857', source=ctx.providers.Esri.WorldShadedRelief, alpha=1, attribution='')
                except:
                    try:
                        ctx.add_basemap(ax_panel, crs='EPSG:3857', source=ctx.providers.Esri.WorldTerrain, alpha=1, attribution='')
                    except:
                        pass
                
                # Plot ice extent within panel bounds
                if not gdf.empty:
                    panel_box = box(panel_bounds[0], panel_bounds[1], panel_bounds[2], panel_bounds[3])
                    gdf_clipped = gdf.clip(panel_box)
                    if not gdf_clipped.empty:
                        gdf_clipped_wm = gdf_clipped.to_crs(epsg=3857)
                        gdf_clipped_wm.plot(ax=ax_panel, 
                                          color=ANIMATION_CONFIG['animation_colors']['ice_interior'], 
                                          edgecolor=ANIMATION_CONFIG['animation_colors']['ice_rim'], 
                                          alpha=0.8, linewidth=0.5)
                
                ax_panel.set_xticks([])
                ax_panel.set_yticks([])
                ax_panel.set_aspect('equal', adjustable='box')  # Maintain square aspect
                
                # Re-apply colored border (gets cleared with ax.clear())
                inset_config = ANIMATION_CONFIG['inset_map']
                style_config = inset_config['style']
                panel_colors = [style_config.get('panel_1_color', 'blue'), 
                               style_config.get('panel_2_color', 'orange')]
                panel_linewidth = style_config.get('panel_linewidth', 2)
                color = panel_colors[panel_idx % len(panel_colors)]
                
                for spine in ax_panel.spines.values():
                    spine.set_edgecolor(color)
                    spine.set_linewidth(panel_linewidth)
                    spine.set_visible(True)
                
                # Add north arrow to each panel using configurable position
                panel_config = panel_configs[panel_idx]
                arrow_x = panel_config.get('north_arrow_x', 0.9)
                arrow_y = panel_config.get('north_arrow_y', 0.9)
                add_north_arrow(ax_panel, x=arrow_x, y=arrow_y)
            
            # Re-add panel titles (they get cleared with ax.clear())
            title_padding = dual_panel_config.get('title_padding', 0.05)
            
            for ax, panel_config in [(ax_map[0], panel1_config), (ax_map[1], panel2_config)]:
                if panel_config.get('title'):
                    # Calculate base position
                    if title_position == 'top':
                        base_y = 1.0 + title_padding
                        va = 'bottom'
                    else:
                        base_y = -title_padding
                        va = 'top'
                    
                    # Apply individual panel offsets
                    title_offset_x = panel_config.get('title_offset_x', 0.0)
                    title_offset_y = panel_config.get('title_offset_y', 0.0)
                    
                    # Calculate final position
                    x_pos = 0.5 + title_offset_x * 0.5  # Scale offset to reasonable range
                    y_pos = base_y + title_offset_y * 0.2  # Scale vertical offset
                    
                    title_kwargs = {
                        'transform': ax.transAxes, 
                        'ha': 'center', 
                        'va': va,
                        'fontsize': title_fontsize, 
                        'fontweight': 'bold',
                        'color': title_color
                    }
                    
                    if title_background:
                        title_kwargs['bbox'] = dict(boxstyle='round,pad=0.5', 
                                                   facecolor='white', alpha=0.9, edgecolor='gray')
                    
                    ax.text(x_pos, y_pos, panel_config['title'], **title_kwargs)
            
            # Add year label
            year_config = ANIMATION_CONFIG['year_label']
            pos_config = year_config['position']
            style_config = year_config['style']
            
            fig.text(pos_config['x'], pos_config['y'], f'Year: {year:,}', 
                    fontsize=style_config['fontsize'], 
                    fontweight=style_config['fontweight'],
                    color=style_config['color'],
                    bbox=dict(boxstyle=style_config['box_style'], 
                             facecolor=style_config['background_color'], 
                             alpha=style_config['background_alpha']),
                    horizontalalignment=pos_config['ha'],
                    verticalalignment=pos_config['va'],
                    transform=fig.transFigure)
            
            # Update time tracker line in extent plot
            if ax_extent is not None and extent_stats is not None and time_tracker_line is not None:
                y_min, y_max = ax_extent.get_ylim()
                time_tracker_line.set_data([year, year], [y_min, y_max])
            
        except Exception as e:
            print(f"Warning: Could not process frame {frame_idx} (timestep {timestep}): {e}")
            for ax_panel in ax_map:
                ax_panel.text(0.5, 0.5, f'Error loading timestep {timestep}', 
                             transform=ax_panel.transAxes, ha='center', va='center',
                             fontsize=12, color='red')
    
    # Create animation
    print(f"Creating animation at {fps} FPS with resolution {resolution}...")
    anim = animation.FuncAnimation(fig, animate_frame, frames=len(shapefiles), 
                                 interval=1000//fps, repeat=True, blit=False)
    
    # Save animation
    print(f"Saving animation to: {output_file}")
    file_ext = output_file.lower().split('.')[-1]
    
    if file_ext in ['mp4', 'mpg', 'mpeg']:
        codec = 'h264' if file_ext == 'mp4' else 'mpeg2video'
        if test_mode:
            bitrate = min(8000, max(4000, len(shapefiles) * 300))
        else:
            duration_seconds = len(shapefiles) / fps
            max_bitrate_kbps = (2000000 * 8) / duration_seconds
            bitrate = min(8000, max(2000, int(max_bitrate_kbps)))
            print(f"Calculated bitrate: {bitrate} kbps for {duration_seconds:.1f}s duration")
        
        if test_mode:
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'slow']
        else:
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'medium']
        
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi, 
                 codec=codec, bitrate=bitrate, extra_args=extra_args)
    else:
        if not output_file.endswith('.mp4'):
            output_file += '.mp4'
        if test_mode:
            bitrate = 6000
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'slow']
        else:
            duration_seconds = len(shapefiles) / fps
            max_bitrate_kbps = (2000000 * 8) / duration_seconds
            bitrate = min(6000, max(2000, int(max_bitrate_kbps)))
            extra_args = ['-pix_fmt', 'yuv420p', '-crf', '23', '-preset', 'medium']
            print(f"Default case - calculated bitrate: {bitrate} kbps")
        
        anim.save(output_file, writer='ffmpeg', fps=fps, dpi=dpi,
                 codec='h264', bitrate=bitrate, extra_args=extra_args)
    
    plt.close()
    print(f"Animation saved successfully: {output_file}")

def main():
    parser = argparse.ArgumentParser(description='Animate Mount Kenya and Kilimanjaro ice extent with dual square panels')
    parser.add_argument('-i', '--input', 
                       help='Input folder containing ICE*.shp files (default: use config setting)')
    parser.add_argument('-o', '--output', required=True,
                       help='Output animation file (.mp4, .mpg, .flv)')
    parser.add_argument('--fps', type=int, default=25,
                       help='Frames per second (default: 25)')
    parser.add_argument('--resolution', default='1024x576',
                       choices=['720x576', '1024x576', '768x576'],
                       help='Video resolution (default: 1024x576)')
    parser.add_argument('--aspect-ratio', default='16:9',
                       choices=['16:9', '4:3'],
                       help='Aspect ratio (default: 16:9)')
    parser.add_argument('--max-extent-year', type=int, default=-27200,
                       help='Year of maximum ice extent for constant frame size (default: -27200)')
    parser.add_argument('--test', action='store_true',
                       help='Test mode: animate only 80 ka to 70 ka time range')
    
    args = parser.parse_args()
    
    # Use input from argument or config
    if args.input:
        input_folder = args.input
    else:
        input_folder = Path(ANIMATION_CONFIG['shapefile_input_folder']).expanduser()
        print(f"Using input folder from config: {input_folder}")
    
    # Validate input folder
    if not os.path.exists(input_folder):
        print(f"Error: Input folder does not exist: {input_folder}")
        sys.exit(1)
    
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
    print(f"  Max extent year: {args.max_extent_year}")
    
    try:
        create_animation(input_folder, args.output, args.fps, args.resolution, args.aspect_ratio, args.max_extent_year, args.test)
    except Exception as e:
        print(f"Error creating animation: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
