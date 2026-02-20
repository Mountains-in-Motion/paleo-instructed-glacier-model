#!/usr/bin/env python3

import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import rasterio
from matplotlib.colors import LinearSegmentedColormap

# CONFIG SECTION
CONFIG = {
    'input_directory': 'sierra_nevada_thk_files/',
    'orientation': 'portrait',  # 'portrait' or 'landscape'
    'output_filename': 'ice_thickness_panels.png',
    'figure_size': (10, 8) if 'portrait' else (8, 12),
    'dpi': 300,
    'colormap': 'Blues',
    'vmin': 0,
    'vmax': 1300,  # Universal max thickness for colorbar
    'zoom_factor': 1.3,  # Zoom level: 1.0 = no zoom, >1.0 = zoom in, <1.0 = zoom out
    'pan_x': 0.5,  # Pan horizontally: -1.0 = far left, 0.0 = center, 1.0 = far right
    'pan_y': 0.0   # Pan vertically: -1.0 = bottom, 0.0 = center, 1.0 = top
}

def get_time_from_filename(filename):
    """Extract time from filename like 'thk--127000.tif' -> -127000"""
    basename = os.path.basename(filename)
    time_str = basename.replace('thk--', '').replace('.tif', '')
    return -int(time_str)

def load_and_sort_files(input_dir):
    """Load all .tif files and sort by time"""
    pattern = os.path.join(input_dir, 'thk--*.tif')
    files = glob.glob(pattern)
    
    # Sort by time (most negative first, going to present)
    files_with_times = [(f, get_time_from_filename(f)) for f in files]
    files_with_times.sort(key=lambda x: x[1])  # Sort by time
    
    return files_with_times

def setup_subplot_layout(orientation):
    """Setup subplot arrangement based on orientation"""
    if orientation == 'portrait':
        # 2 rows, 3 columns: [[1,2,3], [4,5,6]]
        return 2, 3, [(0,0), (0,1), (0,2), (1,0), (1,1), (1,2)]
    else:  # landscape
        # 3 rows, 2 columns: [[1,4], [2,5], [3,6]]
        return 3, 2, [(0,0), (1,0), (2,0), (0,1), (1,1), (2,1)]

def format_time_label(time_years):
    """Format time in years to ka format"""
    if time_years == 0:
        return "Present"
    else:
        ka = abs(time_years) / 1000
        return f"{ka:.0f}ka"

def apply_zoom_and_pan(extent, zoom_factor, pan_x, pan_y):
    """Apply zoom factor and panning to extent"""
    # Calculate original center point and dimensions
    original_center_x = (extent[0] + extent[1]) / 2
    original_center_y = (extent[2] + extent[3]) / 2
    original_width = extent[1] - extent[0]
    original_height = extent[3] - extent[2]
    
    # Calculate panned center point
    # pan_x: -1.0 = far left, 0.0 = center, 1.0 = far right
    # pan_y: -1.0 = bottom, 0.0 = center, 1.0 = top
    pan_offset_x = pan_x * (original_width / 4)  # Allow panning up to 1/4 of the width
    pan_offset_y = pan_y * (original_height / 4)  # Allow panning up to 1/4 of the height
    
    center_x = original_center_x + pan_offset_x
    center_y = original_center_y + pan_offset_y
    
    # Calculate new width and height based on zoom
    if zoom_factor == 1.0 and pan_x == 0.0 and pan_y == 0.0:
        return extent
        
    new_width = original_width / zoom_factor
    new_height = original_height / zoom_factor
    
    # Calculate new extent centered on the panned point
    new_extent = [
        center_x - new_width/2,  # left
        center_x + new_width/2,  # right
        center_y - new_height/2, # bottom
        center_y + new_height/2  # top
    ]
    
    return new_extent

def plot_thickness_raster(ax, filepath, time_years):
    """Plot a single thickness raster"""
    with rasterio.open(filepath) as src:
        data = src.read(1)  # Read first band
        data_original = data.copy()  # Keep original for contour
        
        # Get extent
        original_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
        extent = original_extent
        
        # Create coordinate grid lines manually
        # Calculate reasonable grid spacing
        x_range = extent[1] - extent[0]
        y_range = extent[3] - extent[2]
        
        # Create grid lines every ~10% of the range
        x_step = x_range / 10
        y_step = y_range / 10
        
        # Round to nice values
        x_step = round(x_step, -int(np.floor(np.log10(abs(x_step)))))
        y_step = round(y_step, -int(np.floor(np.log10(abs(y_step)))))
        
        # Create grid line positions
        x_lines = np.arange(extent[0], extent[1] + x_step, x_step)
        y_lines = np.arange(extent[2], extent[3] + y_step, y_step)
        
        # Draw vertical grid lines
        for x in x_lines:
            ax.axvline(x, color='lightgrey', linestyle='-', linewidth=0.5, alpha=0.7, zorder=0)
        
        # Draw horizontal grid lines  
        for y in y_lines:
            ax.axhline(y, color='lightgrey', linestyle='-', linewidth=0.5, alpha=0.7, zorder=0)
        
        # Create coordinate arrays for masking grid under ice
        height, width = data_original.shape
        x = np.linspace(extent[0], extent[1], width)
        y = np.linspace(extent[2], extent[3], height)  # Fixed: proper order for geographic coords
        X, Y = np.meshgrid(x, y)
        
        # Create mask where ice exists and apply to background
        ice_mask_bool = data_original > 0
        
        # Create a white overlay to hide grid under ice areas
        ice_overlay = np.ones_like(data_original, dtype=float)
        ice_overlay[~ice_mask_bool] = np.nan  # Make non-ice areas transparent
        ax.imshow(ice_overlay, extent=extent, origin='lower', cmap='Greys_r', 
                 vmin=0, vmax=1, alpha=0.8)
        
        # Mask zero values for color plot
        data = np.ma.masked_where(data == 0, data)
        
        # Plot ice thickness with extent and universal scale
        im = ax.imshow(data, extent=extent, cmap=CONFIG['colormap'], 
                      origin='lower', interpolation='nearest',
                      vmin=CONFIG['vmin'], vmax=CONFIG['vmax'])
        
        # Create binary mask for ice presence contour
        ice_mask = (data_original > 0).astype(int)
        
        # Draw contour at 0.5 level (boundary between 0 and 1)
        contours = ax.contour(X, Y, ice_mask, levels=[0.5], colors='black', linewidths=1.5)
        
        # Remove all ticks and labels
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xlabel('')
        ax.set_ylabel('')
        
        # Add title in white box at top of panel
        title_text = format_time_label(time_years)
        ax.text(0.05, 0.95, title_text, transform=ax.transAxes, 
                bbox=dict(boxstyle="round,pad=0.3", facecolor='white', alpha=0.8),
                fontsize=12, fontweight='bold', verticalalignment='top')
        
        # Apply zoom and pan by setting axis limits
        if CONFIG['zoom_factor'] != 1.0 or CONFIG['pan_x'] != 0.0 or CONFIG['pan_y'] != 0.0:
            view_extent = apply_zoom_and_pan(original_extent, CONFIG['zoom_factor'], CONFIG['pan_x'], CONFIG['pan_y'])
            ax.set_xlim(view_extent[0], view_extent[1])
            ax.set_ylim(view_extent[2], view_extent[3])
        
    return im

def create_empty_panel(ax, time_years, reference_extent=None):
    """Create an empty panel for missing data with matching aspect ratio"""
    # Set light gray background
    ax.set_facecolor('#f0f0f0')
    
    # Set same extent as data panels if available
    if reference_extent:
        # Apply zoom and pan by setting axis limits (same as data panels)
        if CONFIG['zoom_factor'] != 1.0 or CONFIG['pan_x'] != 0.0 or CONFIG['pan_y'] != 0.0:
            view_extent = apply_zoom_and_pan(reference_extent, CONFIG['zoom_factor'], CONFIG['pan_x'], CONFIG['pan_y'])
            ax.set_xlim(view_extent[0], view_extent[1])
            ax.set_ylim(view_extent[2], view_extent[3])
        else:
            ax.set_xlim(reference_extent[0], reference_extent[1])
            ax.set_ylim(reference_extent[2], reference_extent[3])
        # Don't force aspect ratio - let it match the data panels naturally
    
    # Add grey grid (visible since no ice to hide it)
    if reference_extent:
        # Use zoomed/panned extent for grid if zooming or panning
        if CONFIG['zoom_factor'] != 1.0 or CONFIG['pan_x'] != 0.0 or CONFIG['pan_y'] != 0.0:
            grid_extent = apply_zoom_and_pan(reference_extent, CONFIG['zoom_factor'], CONFIG['pan_x'], CONFIG['pan_y'])
        else:
            grid_extent = reference_extent
            
        # Create coordinate grid lines manually
        x_range = grid_extent[1] - grid_extent[0]
        y_range = grid_extent[3] - grid_extent[2]
        
        # Create grid lines every ~10% of the range
        x_step = x_range / 10
        y_step = y_range / 10
        
        # Round to nice values
        x_step = round(x_step, -int(np.floor(np.log10(abs(x_step)))))
        y_step = round(y_step, -int(np.floor(np.log10(abs(y_step)))))
        
        # Create grid line positions
        x_lines = np.arange(grid_extent[0], grid_extent[1] + x_step, x_step)
        y_lines = np.arange(grid_extent[2], grid_extent[3] + y_step, y_step)
        
        # Draw vertical grid lines
        for x in x_lines:
            ax.axvline(x, color='lightgrey', linestyle='-', linewidth=0.5, alpha=0.7, zorder=0)
        
        # Draw horizontal grid lines  
        for y in y_lines:
            ax.axhline(y, color='lightgrey', linestyle='-', linewidth=0.5, alpha=0.7, zorder=0)
    
    # Remove all ticks and labels
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel('')
    ax.set_ylabel('')
    
    # Add title in white box at top of panel
    title_text = format_time_label(time_years)
    ax.text(0.05, 0.95, title_text, transform=ax.transAxes, 
            bbox=dict(boxstyle="round,pad=0.3", facecolor='white', alpha=0.8),
            fontsize=12, fontweight='bold', verticalalignment='top')
    
    # Keep spines for consistent appearance
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color('gray')

def main():
    # Load and sort files
    files_with_times = load_and_sort_files(CONFIG['input_directory'])
    
    print(f"Found {len(files_with_times)} thickness files:")
    for filepath, time in files_with_times:
        print(f"  {os.path.basename(filepath)} -> {time} years")
    
    # Create 6 panels: use actual file times for first files, then fill empty panels
    # Always have 6 panels total, with Present Day (0) as the last panel
    actual_times = [time for _, time in files_with_times] if files_with_times else []
    
    # Create 6 time slots: first N are actual files, rest are interpolated/empty
    panel_times = []
    if len(actual_times) >= 5:
        # Use first 5 files + Present Day
        panel_times = sorted(actual_times)[:5] + [0]
    else:
        # Use all available files + fill with interpolated times + Present Day
        if actual_times:
            min_time = min(actual_times)
            # Create evenly spaced times from oldest to present
            all_times = np.linspace(min_time, 0, 6).astype(int)
            panel_times = all_times.tolist()
        else:
            # Fallback times
            panel_times = [-120000, -96000, -72000, -48000, -24000, 0]
    
    print(f"Panel time periods: {[format_time_label(t) for t in panel_times]}")
    
    # Setup figure with space for colorbar
    nrows, ncols, positions = setup_subplot_layout(CONFIG['orientation'])
    
    if CONFIG['orientation'] == 'portrait':
        fig = plt.figure(figsize=(CONFIG['figure_size'][0] + 1.5, CONFIG['figure_size'][1]))
        gs = fig.add_gridspec(nrows, ncols + 1, width_ratios=[1, 1, 1, 0.1], 
                             wspace=0.05, hspace=0.05)
    else:  # landscape
        fig = plt.figure(figsize=(CONFIG['figure_size'][0] + 1.5, CONFIG['figure_size'][1]))
        gs = fig.add_gridspec(nrows, ncols + 1, width_ratios=[1, 1, 0.1], 
                             wspace=0.05, hspace=0.05)
    
    # Create mapping from actual times to files
    file_mapping = {}
    for filepath, time in files_with_times:
        file_mapping[time] = filepath
    
    # Get reference extent from first available file
    reference_extent = None
    if files_with_times:
        with rasterio.open(files_with_times[0][0]) as src:
            reference_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
    
    # Plot all 6 panels
    ims = []
    for i in range(6):
        panel_time = panel_times[i]
        row, col = positions[i]
        ax = fig.add_subplot(gs[row, col])
        
        if panel_time in file_mapping:
            # Plot existing data
            im = plot_thickness_raster(ax, file_mapping[panel_time], panel_time)
            ims.append(im)
        else:
            # Create empty panel with matching extent
            create_empty_panel(ax, panel_time, reference_extent)
            # Create dummy image for colorbar consistency
            dummy_data = np.array([[CONFIG['vmin'], CONFIG['vmax']]])
            im = ax.imshow(dummy_data, alpha=0, vmin=CONFIG['vmin'], vmax=CONFIG['vmax'], 
                          cmap=CONFIG['colormap'], extent=reference_extent, origin='lower')
            ims.append(im)
    
    # Add single colorbar on the right
    if CONFIG['orientation'] == 'portrait':
        cbar_ax = fig.add_subplot(gs[:, -1])
    else:  # landscape
        cbar_ax = fig.add_subplot(gs[:, -1])
    
    cbar = plt.colorbar(ims[0], cax=cbar_ax)
    cbar.set_label('Ice Thickness (m)', rotation=270, labelpad=20, fontsize=12)
    
    # Save figure
    output_path = CONFIG['output_filename']
    plt.savefig(output_path, dpi=CONFIG['dpi'], bbox_inches='tight')
    print(f"\nFigure saved as: {output_path}")
    
    plt.show()

if __name__ == "__main__":
    main()
