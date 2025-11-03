"""
Validation procedure for IGM paleo glacier benchmark simulations from GLACIMONTIS. This script does:
        1. Runs three different validation methods
        2. Prints the combined results and outputs .csv files describing the combined ranked validations results
sjurbarndon@proton.me
"""

import geopandas as gpd
import pandas as pd
import json
import csv
import os
from shapely.geometry import Polygon
from os.path import exists
from typing import Dict, List, Tuple, Any
from pyproj import CRS


# CHANGE THESE PER VALIDATION:

VALIDATION_FILE_PATH="../../data/validation/7_european_alps/lgm_validation.shp" # full path to shape validation
SIMULATION_FILE_PATH="../../data/benchmark/european_alps/simulation_european_alps.shp"
BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/7_european_alps/european_alps_bb.shp" # full path to the bounding box

# VALIDATION_FILE_PATH="../../data/benchmark/himalaya/validation_himalaya_v2.shp" # full path to shape validation
# SIMULATION_FILE_PATH="../../data/benchmark/himalaya/simulation_himalaya.shp"
# BOUNDING_BOX_PATH= "../../data/benchmark/himalaya/himalaya_bb.shp" # full path to the bounding box

# VALIDATION_FILE_PATH="../../data/benchmark/nevado_de_chani/validation_nevado_de_chani.shp" # full path to shape validation
# SIMULATION_FILE_PATH="../../data/benchmark/nevado_de_chani/simulation_nevado_de_chani.shp"
# BOUNDING_BOX_PATH= "../../data/benchmark/nevado_de_chani/nevado_de_chani_bb.shp" # full path to the bounding box

def main():
    # ---- Loading validation data 
    # load files from calibration ensemble
    bounding_box = gpd.read_file(BOUNDING_BOX_PATH)
    validation_lgm = gpd.read_file(VALIDATION_FILE_PATH)
    simulation_lgm = gpd.read_file(SIMULATION_FILE_PATH)

    # Get the UTM projection of the validation data and the 
    local_mountain_range_utm_crs = get_utm_crs(validation_lgm)

    # ---- Run validation methods to get indevidual ranked lists
    print("\nStarting Validation...\n")
    
    ########################################### 
    ###  Validate method 1: Area Difference ### 
    ########################################### 

    print("Area difference at LGM:")
    lgm_area_difference = validate_area_difference_at_lgm(simulation_lgm, validation_lgm, local_mountain_range_utm_crs)
    validation_area_lgm = validation_lgm.to_crs(local_mountain_range_utm_crs).area.sum()/1_000_000 # km^2
    percentage_area_diff_lgm = calculate_score_percentage_to_comparison(lgm_area_difference, validation_area_lgm)

    ########################################### 
    ### Validate method 2: Confusion Matrix ###
    ########################################### 

    print("\nNext method:\n")
    lgm_confusion_matrix_scores, lgm_correct_presence_km2, lgm_overestimation_km2, lgm_underestimation_km2, lgm_correct_absence_km2 = validate_confusion_matrix_at_lgm(simulation_lgm, validation_lgm, bounding_box, local_mountain_range_utm_crs) 

    # Calculate LGM Percentage scores (compared to validation area)
    percentage_correct_presence_lgm = lgm_correct_presence_km2 / validation_area_lgm * 100 
    percentage_overestimation_lgm = lgm_overestimation_km2 / validation_area_lgm * 100
    percentage_underestimation_lgm = lgm_underestimation_km2 / validation_area_lgm * 100

    bounding_box_local_crs = bounding_box.to_crs(local_mountain_range_utm_crs)
    validation_lgm_local_crs = validation_lgm.to_crs(local_mountain_range_utm_crs)

    bounding_box_local_union = bounding_box_local_crs.union_all()
    validation_lgm_local_union = validation_lgm_local_crs.union_all()

    area_of_validation_absence_geometry = bounding_box_local_union.difference(validation_lgm_local_union)
    area_of_validation_absence_area_km2 = area_of_validation_absence_geometry.area / 1_000_000 # km2
    percentage_correct_absence_lgm = lgm_correct_absence_km2 / area_of_validation_absence_area_km2 * 100

    ################################################# 
    ### Validate method 4: Critical Success Index ###
    ################################################# 

    print("\nNext method:\n")
    lgm_csi_score = validate_critical_success_index_at_lgm(simulation_lgm, validation_lgm, bounding_box, local_mountain_range_utm_crs)

    ########################################
    ### Print and Output ranking tables  ###
    ########################################
    print("\n")
    make_benchmark_table(
                (lgm_csi_score, "CSI Score"), 
                (lgm_confusion_matrix_scores,"Confusion Matrix Score"),
                (lgm_area_difference,"Area Difference (km^2)"),
                (percentage_area_diff_lgm,"Area Difference (%)"),
                (percentage_overestimation_lgm,"Overestimation (%)"),
                (percentage_underestimation_lgm,"Underestimation (%)"),
                (percentage_correct_presence_lgm,"Correct Presence (%)"),
                (percentage_correct_absence_lgm,"Correct Absence (%)"),
            )

def make_benchmark_table(*variables):
    """
    Creates a markdown format table with parameter names and values.
    
    Parameters:
    -----------
    *variables : tuple
        Variable number of tuples in the format (value, "Parameter Name")
        If just a value is passed without a name, it will use a generic name.
    
    Example:
    --------
    make_validation_table(
        (0.95, "LGM Precipitation Adjust"),
        (2.1, "Sliding Factor"),
        (0.8, "SMB Melt Factor"),
        (1.2, "PAF"),
    )
    """
    # Parse variables and their names
    rows = []
    
    for i, var in enumerate(variables):
        if isinstance(var, tuple) and len(var) == 2:
            # Variable with custom name: (value, "name")
            value, name = var
            rows.append((name, value))
        else:
            # Variable without custom name
            rows.append((f"Parameter {i+1}", var))
    
    # Build header
    header = "| Parameter | Value |"
    separator = "|---|---|"
    
    # Print header
    print(header)
    print(separator)
    
    # Print rows
    for name, value in rows:
        print(f"| {name} | {value} |")

def calculate_score_percentage_to_comparison(input_value, comparison_value):
    return input_value / comparison_value * 100 

def load_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    """
    This method loads a specific shapefile from a linked directory (default paleo IGM result saving directory)
    """
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    return gpd.read_file(os.path.expanduser(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp'))

def check_exist_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    """
    Check if spesific shapefile exists (default paleo IGM result saving directory)
    """
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    return exists(os.path.expanduser(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp'))

def convert_year_to_filename(year):
    """Converts the year to time step format for the purpose of naming. e.g.:
    - ICE00000..shp (present-day: the year 2000) 
	- ICE00010.shp (100 years ago)
	- ICE00100.shp (1000 years ago)
	- ICE01000.shp (10.000 years ago) 
	- ICE13000.shp (130.000 years ago) 

    This functio. 
    """
    present_year = 2000            
    difference_to_present = 0 
    year = int(year)
    if year < 0:
        difference_to_present = abs(year) + present_year
    else:
        difference_to_present = present_year - year 

    timestep_number = difference_to_present/10

    # Takes the time_step string and creates a unique name with the timestep format: ICE00010
    time_step = int(timestep_number)
    with_leading_zeros = ("{:05d}".format(time_step))
    time_step_format_new_name = "ICE" + with_leading_zeros
    return time_step_format_new_name


def dict_to_ranked_list(score_dict, reverse=True):
    """
    Convert a dictionary of scores into a ranked list of items.
    
    Args:
        score_dict: Dictionary mapping item IDs to scores 
                    (e.g., {'1': 0.995, '2': 0.998, '3': 0.992, ...})
        reverse: If True, higher scores are better (rank first).
                 If False, lower scores are better (rank first).
    
    Returns:
        List of item IDs (as strings) in ranked order from best to worst.
        
    Example:
        >>> scores = {'1': 0.95, '2': 0.98, '3': 0.92, '4': 0.99}
        >>> dict_to_ranked_list(scores, reverse=True)
        ['4', '2', '1', '3']  # Item '4' has highest score (0.99)
    """
    # Sort items by their scores
    sorted_items = sorted(score_dict.items(), key=lambda x: x[1], reverse=reverse)
    # Return just the item IDs in ranked order
    return [item_id for item_id, score in sorted_items]

def combine_ranked_lists(*lists, weights=None):
    """
    Combines multiple ranked lists into a single ranked list using weighted averaging.
    
    Args:
        *lists: Variable number of ranked lists. Each list contains items in order
                from highest rank (position 0) to lowest rank (last position).
        weights: Optional list of weights for each input list. If None, all lists
                 are weighted equally. Weights will be normalized to sum to 1.
    
    Returns:
        A list of items sorted by their combined weighted rank (best to worst).
    
    Example:
        >>> list1 = ['3', '2', '12', '1']
        >>> list2 = ['2', '3', '1', '12']
        >>> combine_ranked_lists(list1, list2)
        ['2', '3', '1', '12']
        >>> combine_ranked_lists(list1, list2, weights=[0.7, 0.3])
        ['3', '2', '1', '12']
    """
    if not lists:
        return []
    
    num_lists = len(lists)
    
    # Set default weights if not provided
    if weights is None:
        weights = [1.0 / num_lists] * num_lists
    else:
        if len(weights) != num_lists:
            raise ValueError(f"Number of weights ({len(weights)}) must match number of lists ({num_lists})")
        # Normalize weights to sum to 1
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]
    
    # Calculate weighted average rank for each item
    item_scores = {}
    
    for list_idx, ranked_list in enumerate(lists):
        weight = weights[list_idx]
        for rank, item in enumerate(ranked_list):
            # rank 0 is best, so lower numbers are better
            if item not in item_scores:
                item_scores[item] = 0
            item_scores[item] += rank * weight
    
    # Sort items by their weighted average rank (lower is better)
    sorted_items = sorted(item_scores.items(), key=lambda x: x[1])
    
    return [item for item, score in sorted_items]

def get_utm_crs(geometry):
    """Get UTM zone from geometry bounds"""
    bounds = geometry.total_bounds  # This gives a single array [minx, miny, maxx, maxy]
    
    center_lon = (bounds[0] + bounds[2]) / 2  # (minx + maxx) / 2
    center_lat = (bounds[1] + bounds[3]) / 2  # (miny + maxy) / 2
    
    utm_zone = int((center_lon + 180) / 6) + 1
    hemisphere = 'north' if center_lat >= 0 else 'south'
    
    utm_crs = CRS.from_dict({'proj': 'utm', 'zone': utm_zone, 'datum': 'WGS84', 'south': hemisphere == 'south'})
    return utm_crs

def get_local_lgm_for_each_calibration_simulation(utm_crs, start_lgm_range, end_lgm_range, time_step):
    local_lgm_year_per_calibration_simulation = {}


    #Loop through the 27 calibration simulations and get a max extent year for each
    for simulation_index in range(1, 28):
        simulation_number = str(simulation_index)

        lgm_range_areas = {}

        for lgm_year_step in range(start_lgm_range, end_lgm_range+1, time_step):
            lgm_year_filename = convert_year_to_filename(lgm_year_step)
            # print(f"Checking area of lgm_year_step: {lgm_year_step}, lgm_year_filename: {lgm_year_filename}")
            if check_exist_spesific_calibration_simulation(simulation_number, lgm_year_filename):
                time_step_extent = load_spesific_calibration_simulation(simulation_number, lgm_year_filename)
                time_step_area = time_step_extent.to_crs(utm_crs).area_km2.sum() # km^2    
                lgm_range_areas[lgm_year_step] = time_step_area

                lgm_year = max(lgm_range_areas, key=lgm_range_areas.get)
                max_area = lgm_range_areas[lgm_year]
            else: 
                #print(f"The time step {lgm_year_step}/{lgm_year_filename} does not exist and/or does not contain any ice")

                lgm_year = -20_000
                max_area = 0

        print(f"Simulation #{simulation_number}, LGM year: {lgm_year}, area: {max_area}")

        local_lgm_year_per_calibration_simulation[simulation_number] = [lgm_year, max_area]
    return local_lgm_year_per_calibration_simulation

def save_dict_to_csv(data, filename):
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        for key, values in data.items():
            writer.writerow([key] + values)
    
    print(f"Data saved to {filename}")

def load_dict_from_csv(filename):
    if not os.path.exists(filename):
        print(f"File '{filename}' does not exist.")
        return None
    
    print("\nLGM year data file found!")
    
    data = {}
    with open(filename, 'r', newline='') as f:
        reader = csv.reader(f)
        for row in reader:
            key = row[0]
            values = []
            for val in row[1:]:
                try:
                    # Try to convert to float
                    num = float(val)
                    # If it's a whole number, convert to int
                    if num.is_integer():
                        values.append(int(num))
                    else:
                        values.append(num)
                except ValueError:
                    # Keep as string if conversion fails
                    values.append(val)
            data[key] = values
    
    print(f"Data loaded from {filename}")
    return data

def validate_area_difference_at_lgm(simulation_data, validation_data, utm_crs):
    area_differences = {}
    validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    local_lgm_area = simulation_data.to_crs(utm_crs).area.sum()/1_000_000
    print(f"Simulation area {local_lgm_area} km^2")
    print(f"Validation area {validation_area} km^2")

    # compare area to validation data
    area_difference = abs(local_lgm_area - validation_area) 
    return area_difference 

def validate_critical_success_index_at_lgm(simulation_shape, validation_shape, bounding_box, utm_crs):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_shape = simulation_shape.to_crs(utm_crs)
    validation_shape = validation_shape.to_crs(utm_crs)
    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set

    print("Performing critical success index validation for LGM...")

    simulation_union = simulation_shape.union_all()

    # Get intersect of simulation_shape and validation_shape 
    correct_presence = simulation_union.intersection(validation_union) 
    correct_presence = correct_presence.area / 1_000_000 # km^2
    correct_presence_km2 = correct_presence

    # Get simulation_shape - validation_shape
    simulation_overestimate = simulation_union.difference(validation_union)
    simulation_overestimate = simulation_overestimate.area / 1_000_000
    overestimation_km2 = simulation_overestimate

    # Get validation_shape - simulation_shape
    simulation_underestimate = validation_union.difference(simulation_union) 
    simulation_underestimate  = simulation_underestimate.area / 1_000_000
    underestimation_km2 = simulation_underestimate

    # Calculate the final score of the critical sucess index and add it to the dictionary
    critical_success_index = correct_presence / (correct_presence + simulation_overestimate + simulation_underestimate)
    simulation_score = critical_success_index * 100

    print(f"Critical Success Index: {critical_success_index}")
    print(f"Validation area: {validation_union.area / 1_000_000:.2f} km²")
    print(f"Simulation area: {simulation_union.area / 1_000_000:.2f} km²")
    print(f"Intersection area: {correct_presence_km2:.2f} km²")
    print(f"Overestimation area: {overestimation_km2:.2f} km²")
    print(f"Underestimation area: {underestimation_km2:.2f} km²")

    return simulation_score

def validate_confusion_matrix_at_lgm(simulation_shape, validation_shape, bounding_box, utm_crs):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_shape = simulation_shape.to_crs(utm_crs)
    validation_shape = validation_shape.to_crs(utm_crs)
    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set

    bounding_box = bounding_box.to_crs(utm_crs)
    bounding_box_union = bounding_box.union_all()

    print("Performing confusion matrix validation for LGM...")
    simulation_union = simulation_shape.union_all()

    # Get intersect of simulation_shape and validation_shape 
    correct_presence = simulation_union.intersection(validation_union) 
    correct_presence = correct_presence.area / 1_000_000 # km^2
    correct_presence_km2 = correct_presence

    # Get simulation_shape - validation_shape
    simulation_overestimate = simulation_union.difference(validation_union)
    simulation_overestimate = simulation_overestimate.area / 1_000_000
    overestimation_km2 = simulation_overestimate

    # Get validation_shape - simulation_shape
    simulation_underestimate = validation_union.difference(simulation_union) 
    simulation_underestimate  = simulation_underestimate.area / 1_000_000
    underestimation_km2 = simulation_underestimate

    # Get the correct absence of ice by bounding box - uinion of validation and simulation
    correct_absence = bounding_box_union.difference(simulation_union.union(validation_union))
    correct_absence = correct_absence.area / 1_000_000
    correct_absence_km2 = correct_absence

    # Calculate the final score of the confusion matrix and add it to the dictionary
    total_area = correct_presence + correct_absence + simulation_underestimate + simulation_overestimate
    correct_area = correct_presence + correct_absence
    accuracy_score = correct_area / total_area

    simulation_score = accuracy_score * 100

    return simulation_score, correct_presence_km2, overestimation_km2, underestimation_km2, correct_absence_km2

def make_validation_table(ranking: List, *dict_pairs: Tuple[Dict, str], 
                          csv_filename: str = "full_validation_results.csv", format_columns: List[int] = None):
    """
    Create a table from arbitrary number of dictionaries and a ranking list.
    
    Args:
        ranking: List of simulation numbers in desired order (required)
        *dict_pairs: Variable number of (dictionary, name) tuples
        csv_filename: Name for the output CSV file
        
    Example usage:
        create_full_validation_table(
            ranking=[1, 2, 3],
            (dict1, "Method A"),
            (dict2, "Method B"), 
            (dict3, "Method C")
        )
    """
    if not dict_pairs:
        raise ValueError("At least one dictionary pair must be provided")
    
    # Prepare headers
    headers = ["Simulation"] + [name for _, name in dict_pairs]
    
    # Prepare data rows
    rows = []
    for sim in ranking:
        row = [str(sim)]
        for dict_data, _ in dict_pairs:
            row.append(str(dict_data.get(sim, "N/A")))
        rows.append(row)
    
    # Print table to terminal
    print_table_to_terminal(headers, rows, format_columns)
    
    # Save to CSV
    save_table_to_csv(headers, rows, csv_filename)
    
    print(f"\nTable saved to '{csv_filename}'")

def print_table_to_terminal(headers: List[str], rows: List[List[str]], format_columns: List[int] = None, max_header_width: int = 20):
    """
    Print a formatted table to terminal.
    
    Args:
        headers: Column headers
        rows: Data rows
        format_columns: List of column indices to format as floats (0-based). 
                       None means format all columns.
        max_header_width: Maximum width for header text before wrapping (default: 20)
    """
    if format_columns is None:
        format_columns = list(range(1, len(headers)))  # Format all columns
    
    def wrap_text(text: str, max_width: int) -> List[str]:
        """Wrap text into multiple lines if it exceeds max_width."""
        if len(text) <= max_width:
            return [text]
        
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            word_length = len(word)
            # +1 for space between words
            needed_length = word_length if not current_line else current_length + 1 + word_length
            
            if needed_length <= max_width:
                current_line.append(word)
                current_length = needed_length
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = word_length
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return lines
    
    # Wrap headers
    wrapped_headers = [wrap_text(header, max_header_width) for header in headers]
    max_header_lines = max(len(h) for h in wrapped_headers)
    
    # Calculate column widths (considering both headers and data)
    col_widths = []
    for col_idx in range(len(headers)):
        # Max width from wrapped header lines
        header_width = max(len(line) for line in wrapped_headers[col_idx])
        # Max width from data rows
        data_width = max(len(row[col_idx]) for row in rows) if rows else 0
        col_widths.append(max(header_width, data_width))
    
    # Create separator line
    separator = "|" + "|".join("-" * (width + 2) for width in col_widths) + "|"
    
    # Print table
    print("\n" + separator)
    
    # Print headers (with wrapping)
    for line_idx in range(max_header_lines):
        header_row = "|"
        for col_idx, wrapped_header in enumerate(wrapped_headers):
            # Get the line if it exists, otherwise use empty string
            line_text = wrapped_header[line_idx] if line_idx < len(wrapped_header) else ""
            header_row += f" {line_text:<{col_widths[col_idx]}} |"
        print(header_row)
    
    print(separator)
    
    # Print data rows
    for row in rows:
        data_row = "|"
        for i, cell in enumerate(row):
            # Only format if this column is in format_columns
            if format_columns and i in format_columns:
                try:
                    formatted_cell = f"{float(cell):.2f}"
                except (ValueError, TypeError):
                    formatted_cell = cell
            else:
                formatted_cell = cell
            data_row += f" {formatted_cell:<{col_widths[i]}} |"        
        print(data_row)
    
    print(separator)

def save_table_to_csv(headers: List[str], rows: List[List[str]], filename: str):
    """Save table data to CSV file."""
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(headers)
        writer.writerows(rows)

if __name__ == "__main__":
    main()
