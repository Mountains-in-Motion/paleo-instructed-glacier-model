"""
Validation procedure for IGM paleo glacier simulations. This script does:
        1. Checks each calibration simulation for the largest exent within the LGM range
        2. Runs three different validation methods
        3. Prints the combined results and outputs .csv files describing the combined ranked validations results
sjurbarndon@proton.me
"""

import geopandas as gpd
import pandas as pd
import json
import csv
import os
from typing import Dict, List, Tuple, Any
from pyproj import CRS



# CHANGE THESE PER VALIDATION:
# OUTPUT_NAME="albertine_rift_ruwenzori"
# VALIDATION_BASE_PATH="../../data/validation/8_albertine_rift/"
# CURRENT_ENSEMBLE_NAME="albertine_rift_ruwenzori_calibration" # the folder name used in the `igm_run/` directory 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/8_albertine_rift/albertine_rift_ruwenzori_bb.shp" # full path to the bounding box
 
OUTPUT_NAME="east_african_rift"
VALIDATION_BASE_PATH="../../data/validation/4_east_aftican_rift/"
CURRENT_ENSEMBLE_NAME="east_african_rift_500m_full_calibration" # the folder name used in the `igm_run/` directory 
BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/east_african_rift_full_bb.shp" # full path to the bounding box

# OUTPUT_NAME="caucasus"
# VALIDATION_BASE_PATH="../../data/validation/5_caucasus/"
# CURRENT_ENSEMBLE_NAME="caucasus_calibration" # the folder name used in the `igm_run/` directory 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/5_caucasus/caucasus_bb.shp" # full path to the bounding box


#Set input folder base
# CALIBRATION_ENSEMBLE_BASE_PATH="../../igm_run/"
# CALIBRATION_ENSEMBLE_BASE_PATH="~/internal/saga_results/ruwenzori_full_calibration/results_ruwenzori/"
# CALIBRATION_ENSEMBLE_BASE_PATH="~/internal/saga_results/caucasus_full_calibration/"
CALIBRATION_ENSEMBLE_BASE_PATH="~/internal/saga_results/east_african_rift_full_calibration/"


# Specify if the results are linked or not (just the folder name):
# RESULT_LINK_FOLDER="/result_links/"
RESULT_LINK_FOLDER="/results/"

# Specify the local LGM time range 
LOCAL_LGM_RANGE_START = -30000
LOCAL_LGM_RANGE_END = -20000
LGM_RANGE_TIMESTEP = 100

LOCAL_PRESENT_DAY_TIME = 2000


# Keep these as is:
LGM_VALIDATION_PATH = VALIDATION_BASE_PATH + "lgm_validation.shp"
PRESENT_DAY_VALIDATION_PATH = VALIDATION_BASE_PATH + "present_day_validation.shp"
PRESENT_DAY_VOLUME_PATH = VALIDATION_BASE_PATH + "present_day_volume_km3.txt"

def main():
    """
    This script takes a data paths variables as constants and produces a ranked (wheighted) list of simulations in a calibration ensemble for Paleo IGM.

    """
    current_directory = os.getcwd()
    local_save_directory = OUTPUT_NAME + '_calibration_rankings'
    save_directory = os.path.join(current_directory, local_save_directory)    
    if not os.path.exists(save_directory):
        os.makedirs(save_directory)
  
    # convert times to file name convention:
    present_day_filename = convert_year_to_filename(LOCAL_PRESENT_DAY_TIME)


    # ---- Loading validation data 
    # load files from calibration ensemble
    bounding_box = gpd.read_file(BOUNDING_BOX_PATH)
    validation_present_day = gpd.read_file(PRESENT_DAY_VALIDATION_PATH)
    validation_lgm = gpd.read_file(LGM_VALIDATION_PATH)

    # Get the UTM projection of the validation data and the 
    local_mountain_range_utm_crs = get_utm_crs(validation_lgm)

    # Get the dictionary of local LGM year step and max extent area
    print("Calibration Ensemble LGM area analysis...")
    local_LGMs = load_dict_from_csv(save_directory + "/" + OUTPUT_NAME+"_lgm_year.csv")
    if local_LGMs == None: 
        # Perform analysis if scv does not exist yet
        print("\nFinding local LGM year for " + OUTPUT_NAME + ":")
        local_LGMs = get_local_lgm_for_each_calibration_simulation(local_mountain_range_utm_crs, LOCAL_LGM_RANGE_START, LOCAL_LGM_RANGE_END, LGM_RANGE_TIMESTEP)
        save_dict_to_csv(local_LGMs, save_directory + "/" + OUTPUT_NAME+"_lgm_year.csv")

    # ---- Run validation methods to get indevidual ranked lists
    print("\nStarting Validation...\n")
    
    ########################################### 
    ###  Validate method 1: Area Difference ### 
    ########################################### 

    print("Area difference at LGM:")
    list_area_difference_lgm = validate_area_difference_at_lgm(local_LGMs, validation_lgm, local_mountain_range_utm_crs)

    print("\nArea difference at Present Day:")
    list_area_difference_present_day = validate_area_difference_at_present(present_day_filename, validation_present_day, local_mountain_range_utm_crs)

    # Get validation area sum #TODO: don't do this inside the function later
    validation_area_lgm = validation_lgm.to_crs(local_mountain_range_utm_crs).area.sum()/1_000_000 # km^2
    validation_area_present_day = validation_present_day.to_crs(local_mountain_range_utm_crs).area.sum()/1_000_000 # km^2

    # Get dictionary to print the validtion area in the result table
    validation_area_lgm_dict= {str(i): validation_area_lgm for i in range(1, 28)}
    validation_area_present_day_dict = {str(i): validation_area_present_day for i in range(1, 28)}
 
    percentage_area_diff_lgm = {key: value / validation_area_lgm * 100 for key, value in list_area_difference_lgm.items()}
    percentage_area_diff_present_day = {key: value / validation_area_present_day * 100 for key, value in list_area_difference_present_day.items()}

    ########################################### 
    ### Validate method 2: Confusion Matrix ###
    ########################################### 

    print("\nNext method:\n")
    lgm_scores, lgm_correct_presence_km2, lgm_overestimation_km2, lgm_underestiation_km2, lgm_correct_absence_km2 = validate_confusion_matrix_at_lgm(local_LGMs, validation_lgm, bounding_box, local_mountain_range_utm_crs) 
    present_day_scores, present_day_correct_presence_km2, present_day_overestimation_km2, present_day_underestiation_km2, present_day_correct_absence_km2 = validate_confusion_matrix_at_present(present_day_filename, validation_present_day, bounding_box, local_mountain_range_utm_crs) 

    ########################################### 
    ### Validate method 3: Volume           ###
    ########################################### 

    print("\nNext method:\n")
    simulation_volumes, volume_differences = validate_volume_difference()
    volume_differences_list = combine_by_average_value(volume_differences, volume_differences, reverse_order=False)

    # Get dictionary to print the validtion volume in the result table
    validation_volume_value = get_mountain_range_validation_volume()
    validation_dict = {str(i): validation_volume_value for i in range(1, 28)}

    ########################################### 
    ### Combine all rankings to one list    ###
    ########################################### 
    final_ranked_list = combine_ranked_lists(list_area_difference_lgm, list_area_difference_present_day, lgm_scores, present_day_scores, volume_differences_list)
    print(f"\nFinal ranked list: {final_ranked_list}")


    # Make calibration paramters list 
    calibration_lgm_precipitations = {} 
    calibration_sliding_factors =  {}
    calibration_smb_melt_factors = {}
    calibration_polar_amplification_adjustments = {}

    for simulation_number in final_ranked_list:  
        calibration_parameters = get_calibration_simulation_parameters(simulation_number)

        calibration_lgm_precipitations[simulation_number] = calibration_parameters[0]
        calibration_sliding_factors[simulation_number] = calibration_parameters[1]
        calibration_smb_melt_factors[simulation_number] = calibration_parameters[2]
        calibration_polar_amplification_adjustments[simulation_number] = calibration_parameters[3]


    ########################################
    ### Print and Output ranking tables  ###
    ########################################

    # RANK and CALIBRATION PARAMETERS
    make_validation_table(
            final_ranked_list,
            (calibration_lgm_precipitations, "LGM Precipitation Adjust"),
            (calibration_sliding_factors, "Sliding Factor"),
            (calibration_smb_melt_factors, "SMB Melt Factor"),
            (calibration_polar_amplification_adjustments, "PAF"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_calibration_parameters_ranked.csv"
    )

    # Output and print summary validation table
    make_validation_table(
            final_ranked_list,
            (list_area_difference_lgm,"Area Difference LGM (km^2)"),
            (list_area_difference_present_day,"Area Difference Present Day (km^2)"),
            (lgm_scores,"Confusion Matrix LGM (%)"),
            (present_day_scores,"Confusion Matrix Present Day (%)"),
            (volume_differences,"Volume Difference (km^3)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_summary_rankings.csv",
            format_columns=[1,2,5]
    )
    # Output and print summary validationtable for percentages
    make_validation_table(
            final_ranked_list,
            (list_area_difference_lgm,"Area difference LGM (km^2)"),
            (list_area_difference_present_day,"Area difference present day (km^2)"),
            (percentage_area_diff_lgm, "Area Diff LGM (%)"),        
            (percentage_area_diff_present_day, "Area diff present day (%)"),
            (validation_area_lgm_dict, "Validation Area LGM (km^2)"),
            (local_LGMs, "LGM simulated areas [year, km^2]"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_summary_percentage_rankings.csv",
            format_columns=[1,2,3,4,5]
    )
    # Output and print a volume summary
    make_validation_table(
            final_ranked_list,
            (volume_differences, "Volume Difference (km^3)"),
            (simulation_volumes, "Simulated Volume (km^3)"),
            (validation_dict, "Validation Volume (km^3)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_volume_rankings.csv",
            format_columns=[2,3,4]
    )

    # Output and print LGM details
    make_validation_table(
            final_ranked_list,
            (lgm_scores, "LGM Confusion Matrix (%) Score"),
            (lgm_overestimation_km2, "LGM Overestimation (km^2)"),
            (lgm_underestiation_km2, "LGM Underestimation (km^2)"),
            (lgm_correct_presence_km2, "LGM Correct Presence (km^2)"),
            (lgm_correct_absence_km2, "LGM Correct Absence (km^2)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_lgm_detail_rankings.csv",
            format_columns=[2,3,4,5]
    )
    
    # Output and print present day details
    make_validation_table(
            final_ranked_list,
            (present_day_scores, "Present Day Confusion Matrix (%) Score"),
            (present_day_overestimation_km2, "Present Day Overestimation (km^2)"),
            (present_day_underestiation_km2, "Present Day Underestimation (km^2)"),
            (present_day_correct_presence_km2, "Present Day Correct Presence (km^2)"),
            (present_day_correct_absence_km2, "Present Day Correct Absence (km^2)"),
            csv_filename=save_directory + "/" + OUTPUT_NAME + "_present_day_detail_rankings.csv",
            format_columns=[2,3,4,5]
    )

    # Output and save complete scv table with all the parameters
    make_validation_table(
            final_ranked_list,

            # Area Difference
            (list_area_difference_lgm,"Simple Area Difference LGM (km^2)"),
            (list_area_difference_present_day,"Simple Area Difference Present Day (km^2)"),
            #TODO: add validation area here
            (validation_area_lgm_dict, "Validation area LGM"),
            (validation_area_present_day_dict, "Validation Area Present Dkay"),

            # Confusion matrix LGM:
            (lgm_scores, "LGM Confusion Matrix (%) Score"),
            (lgm_overestimation_km2, "LGM Overestimation (km^2)"),
            (lgm_underestiation_km2, "LGM Underestimation (km^2)"),
            (lgm_correct_presence_km2, "LGM Correct Presence (km^2)"),
            (lgm_correct_absence_km2, "LGM Correct Absence (km^2)"),
            #Confusion matrix Present Day:
            (present_day_scores, "Present Day Confusion Matrix (%) Score"),
            (present_day_overestimation_km2,"Present Day Overestimation (km^2)"),
            (present_day_underestiation_km2,"Present Day Underestimation (km^2)"),
            (present_day_correct_presence_km2,"Present Day Correct Presence (km^2)"),
            (present_day_correct_absence_km2,"Present Day Correct Absence (km^2)"),

            #Volume details
            (volume_differences,"Volume Difference (km^3)"),
            (simulation_volumes, "Simulated Volume (km^3)"),
            (validation_dict, "Validation Volume (km^3)"),

            csv_filename=save_directory + "/" + OUTPUT_NAME + "_complete_validation.csv",
            format_columns=[1,2,3,4,6,7,8,9,11,12,13,14,15,16,17]
    )



# This method loads a specific shapefile from a linked directory (default paleo IGM result saving directory)
def load_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    # calibration number must be converted to two digit string (e.g. "08")
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    return gpd.read_file(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp')

def get_calibration_simulation_parameters(calibration_number):
    """
    Takes calibration number (as a string) and returns the calibration simulations key parameters. 
    """
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    with open(os.path.expanduser(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + '/params.json'), 'r') as file:
        data  = json.load(file)
    
    # Get all the calibration paramters:
    calibration_lgm_precipitation = data["LGM_precip_adjustment"]
    calibration_sliding = data["iflo_init_slidingco"]
    calibration_smb_melt_factor = data["smb_melt_factors_calibration"]
    calibration_polar_amplification_adjustment = data["polar_amplification_adjustment"]
    
    return [calibration_lgm_precipitation, calibration_sliding, calibration_smb_melt_factor, calibration_polar_amplification_adjustment]

# This method loads a csv file from the spesific result (calibration number) spesified
def get_spesific_calibration_present_day_volume(calibration_number, year=2000):
    # calibration number must be converted to two digit string (e.g. "08")
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    result_csv_path = CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + RESULT_LINK_FOLDER + ensemble_path + '_result' + '/glacier_extent_and_volume.csv'
    result_dataframe = pd.read_csv(result_csv_path)

    row_index_of_target_year = result_dataframe.index[result_dataframe['time']  == year][0]
    volume = float(result_dataframe.loc[row_index_of_target_year, 'volume'])
    return volume

def get_mountain_range_validation_volume():
    volume = 0
    with open(PRESENT_DAY_VOLUME_PATH,'r') as file:
        volume_text = " ".join(line.rstrip() for line in file)
        volume = float(volume_text)
    return volume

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

def combine_by_average_rank(list1, list2):
    # Create rank dictionaries
    rank1 = {item: i for i, item in enumerate(list1)}
    rank2 = {item: i for i, item in enumerate(list2)}
    
    # Get all unique items
    all_items = set(list1 + list2)
    
    # Calculate average ranks (handle missing items)
    combined = {}
    for item in all_items:
        r1 = rank1.get(item, len(list1))  # Use worst rank if not present
        r2 = rank2.get(item, len(list2))
        combined[item] = (r1 + r2) / 2
    
    # Sort by average rank
    return sorted(combined.keys(), key=combined.get)

def combine_by_average_value(scores_dict1, scores_dict2, reverse_order=True):
    """
    Combine two score dictionaries by averaging their values.
    Returns a sorted list from best (highest) to worst (lowest) average score.
    """
    # Get all unique simulation numbers
    all_simulations = set(scores_dict1.keys()) | set(scores_dict2.keys())
    
    # Calculate average scores
    combined_scores = {}
    for sim in all_simulations:
        score1 = scores_dict1.get(sim, 0)  # Use 0 if simulation missing
        score2 = scores_dict2.get(sim, 0)  # Use 0 if simulation missing
        combined_scores[sim] = (score1 + score2) / 2
    
    # Sort by average score (highest first)
    return sorted(combined_scores.keys(), key=combined_scores.get, reverse=reverse_order)

def average_score_dicts(scores_dict1, scores_dict2):
    """
    Combine two score dictionaries by averaging their values.
    Returns a new dictionary with averaged scores.
    """
    # Get all unique simulation numbers
    all_simulations = set(scores_dict1.keys()) | set(scores_dict2.keys())
    
    # Calculate average scores
    combined_scores = {}
    for sim in all_simulations:
        score1 = scores_dict1.get(sim, 0)  # Use 0 if simulation missing
        score2 = scores_dict2.get(sim, 0)  # Use 0 if simulation missing
        combined_scores[sim] = (score1 + score2) / 2
    
    return combined_scores

def combine_weighted_three(list1, list2, list3, weight1=1/3, weight2=1/3, weight3=1/3):
    # Create rank dictionaries
    rank1 = {item: i for i, item in enumerate(list1)}
    rank2 = {item: i for i, item in enumerate(list2)}
    rank3 = {item: i for i, item in enumerate(list3)}
    
    # Get all unique items
    all_items = set(list1 + list2 + list3)
    
    combined = {}
    for item in all_items:
        r1 = rank1.get(item, len(list1))  # Use worst rank if not present
        r2 = rank2.get(item, len(list2))
        r3 = rank3.get(item, len(list3))
        combined[item] = weight1 * r1 + weight2 * r2 + weight3 * r3
    
    # Sort by weighted rank (lower is better)
    return sorted(combined.keys(), key=combined.get)

def get_utm_crs(geometry):
    """Get UTM zone from geometry bounds"""
    bounds = geometry.total_bounds  # This gives a single array [minx, miny, maxx, maxy]
    
    center_lon = (bounds[0] + bounds[2]) / 2  # (minx + maxx) / 2
    center_lat = (bounds[1] + bounds[3]) / 2  # (miny + maxy) / 2
    
    utm_zone = int((center_lon + 180) / 6) + 1
    hemisphere = 'north' if center_lat >= 0 else 'south'
    
    utm_crs = CRS.from_dict({'proj': 'utm', 'zone': utm_zone, 'datum': 'WGS84', 'south': hemisphere == 'south'})
    return utm_crs

def print_ranking_table(lgm_scores, present_day_scores, higher_is_better=True):
    # Create DataFrame with both LGM and Present Day scores
    df = pd.DataFrame({
        'Simulation': list(lgm_scores.keys()),
        'LGM Accuracy': list(lgm_scores.values()),
        'Present Day Accuracy': list(present_day_scores.values())
    })

    # Optional: Add a combined/average score column
    df['Average Accuracy'] = (df['LGM Accuracy'] + df['Present Day Accuracy']) / 2

    # Sort by combined score (best first)
    df = df.sort_values('Average Accuracy', ascending=not higher_is_better)

    # Format and display
    df = df.round(4)  # Round to 4 decimal places
    print(df.to_string(index=False))   

def get_local_lgm_for_each_calibration_simulation(utm_crs, start_lgm_range, end_lgm_range, time_step):
    local_lgm_year_per_calibration_simulation = {}

    #Loop through the 27 calibration simulations and get a max extent year for each
    for simulation_index in range(1, 28):
        simulation_number = str(simulation_index)

        lgm_range_areas = {}

        for lgm_year_step in range(start_lgm_range, end_lgm_range+1, time_step):
            lgm_year_filename = convert_year_to_filename(lgm_year_step)
            time_step_extent = load_spesific_calibration_simulation(simulation_number, lgm_year_filename)
            time_step_area = time_step_extent.to_crs(utm_crs).area_km2.sum() # km^2    
            lgm_range_areas[lgm_year_step] = time_step_area

        lgm_year = max(lgm_range_areas, key=lgm_range_areas.get)
        max_area = lgm_range_areas[lgm_year]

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

def validate_area_difference_at_lgm(local_lgm_year_areas, validation_data, utm_crs):
    area_differences = {}
    validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    print("Performing area difference validation...")
    print(f"Validation area {validation_area} km^2")

    # Loops through every calibration simulation directory and loads the spesific simulation year shape file for comparison
    for simulation_index in range(1, 28):
        simulation_number = str(simulation_index)

        local_lgm_area = local_lgm_year_areas[simulation_number][1] #'21': [-24000, 482.0],

        # compare area to validation data
        area_difference = abs(local_lgm_area - validation_area)
        area_differences[simulation_number] = area_difference

    return area_differences

def validate_area_difference_at_present(present_day_filename, validation_data, utm_crs):
    area_differences = {}
    validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    print("Performing area difference validation...")
    print(f"Validation area {validation_area} km^2")

    # Loops through every calibration simulation directory and loads the spesific simulation year shape file for comparison
    for simulation_index in range(1, 28):
        simulation_number = str(simulation_index)

        simulation_extent = load_spesific_calibration_simulation(simulation_number, present_day_filename)
        simulation_area = simulation_extent.to_crs(utm_crs).area_km2.sum() # km^2    

        # compare area to validation data
        area_difference = abs(simulation_area - validation_area)
        area_differences[simulation_number] = area_difference

    return area_differences


def validate_confusion_matrix_at_lgm(local_lgm_year_areas, validation_shape, bounding_box, utm_crs):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_scores = {}
    correct_presence_km2 = {}
    overestimation_km2 = {}
    underestimation_km2 = {}
    correct_absence_km2 = {}

    validation_shape = validation_shape.to_crs(utm_crs)
    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set

    bounding_box = bounding_box.to_crs(utm_crs)
    bounding_box_union = bounding_box.union_all()

    print("Performing confusion matrix validation...")


    for simulation_index in range(1,28):
        simulation_number = str(simulation_index)


        local_lgm_year = local_lgm_year_areas[simulation_number][0] # dictionary format like '21': [-24000, 482.0],
        simulation_filename = convert_year_to_filename(local_lgm_year)

        simulation_shape = load_spesific_calibration_simulation(simulation_number, simulation_filename).to_crs(utm_crs)
        simulation_union = simulation_shape.geometry.union_all()

        # Get intersect of simulation_shape and validation_shape 
        correct_presence = simulation_union.intersection(validation_union) 
        correct_presence = correct_presence.area / 1_000_000 # km^2
        correct_presence_km2[simulation_number] = correct_presence

        # Get simulation_shape - validation_shape
        simulation_overestimate = simulation_union.difference(validation_union)
        simulation_overestimate = simulation_overestimate.area / 1_000_000
        overestimation_km2[simulation_number] = simulation_overestimate

        # Get validation_shape - simulation_shape
        simulation_underestimate = validation_union.difference(simulation_union) 
        simulation_underestimate  = simulation_underestimate.area / 1_000_000
        underestimation_km2[simulation_number] = simulation_underestimate

        # Get the correct absence of ice by bounding box - uinion of validation and simulation
        correct_absence = bounding_box_union.difference(simulation_union.union(validation_union))
        correct_absence = correct_absence.area / 1_000_000
        correct_absence_km2[simulation_number] = correct_absence

        # Calculate the final score of the confusion matrix and add it to the dictionary
        total_area = correct_presence + correct_absence + simulation_underestimate + simulation_overestimate
        correct_area = correct_presence + correct_absence
        accuracy_score = correct_area / total_area

        # total_area = correct_presence + simulation_underestimate + simulation_overestimate
        # correct_area = correct_presence
        # accuracy_score = correct_area / total_area

        simulation_scores[simulation_number] = accuracy_score

    return simulation_scores, correct_presence_km2, overestimation_km2, underestimation_km2, correct_absence_km2



def validate_confusion_matrix_at_present(present_day_filename, validation_shape, bounding_box, utm_crs):
    """
    This function computes a confusion matrix score based on simulation_filename, validation_data and the bounding box. 
    """
    simulation_scores = {}
    correct_presence_km2 = {}
    overestimation_km2 = {}
    underestimation_km2 = {}
    correct_absence_km2 = {}

    validation_shape = validation_shape.to_crs(utm_crs)
    validation_union = validation_shape.union_all() # .uinion_all() gives the union of all the smaller polygons in the set

    bounding_box = bounding_box.to_crs(utm_crs)
    bounding_box_union = bounding_box.union_all()

    print("Performing confusion matrix validation...")


    for simulation_index in range(1,28):
        simulation_number = str(simulation_index)
        simulation_shape = load_spesific_calibration_simulation(simulation_number, present_day_filename).to_crs(utm_crs)
        simulation_union = simulation_shape.geometry.union_all()

        # Get intersect of simulation_shape and validation_shape 
        correct_presence = simulation_union.intersection(validation_union) 
        correct_presence = correct_presence.area / 1_000_000 # km^2
        correct_presence_km2[simulation_number] = correct_presence

        # Get simulation_shape - validation_shape
        simulation_overestimate = simulation_union.difference(validation_union)
        simulation_overestimate = simulation_overestimate.area / 1_000_000
        overestimation_km2[simulation_number] = simulation_overestimate

        # Get validation_shape - simulation_shape
        simulation_underestimate = validation_union.difference(simulation_union) 
        simulation_underestimate  = simulation_underestimate.area / 1_000_000
        underestimation_km2[simulation_number] = simulation_underestimate

        # Get the correct absence of ice by bounding box - uinion of validation and simulation
        correct_absence = bounding_box_union.difference(simulation_union.union(validation_union))
        correct_absence = correct_absence.area / 1_000_000
        correct_absence_km2[simulation_number] = correct_absence

        # Calculate the final score of the confusion matrix and add it to the dictionary
        total_area = correct_presence + correct_absence + simulation_underestimate + simulation_overestimate
        correct_area = correct_presence + correct_absence
        accuracy_score = correct_area / total_area

        # total_area = correct_presence + simulation_underestimate + simulation_overestimate
        # correct_area = correct_presence
        # accuracy_score = correct_area / total_area

        simulation_scores[simulation_number] = accuracy_score

    return simulation_scores, correct_presence_km2, overestimation_km2, underestimation_km2, correct_absence_km2

def validate_volume_difference():
    volume_differences = {}
    simulation_volume = {}

    #get to value in textfile in validation folder 
    validation_volume = get_mountain_range_validation_volume()

    print("Performing volume difference validation...")
    print(f"Validation volume (present day): {validation_volume}")

    for simulation_index in range(1, 28):
        simulation_number = str(simulation_index)
        
        # get volume of ice in simulation
        simulated_volume_at_present = get_spesific_calibration_present_day_volume(simulation_number, year=2000)

        volume_difference = abs(simulated_volume_at_present - validation_volume)
        volume_differences[simulation_number] = volume_difference
        simulation_volume[simulation_number] = simulated_volume_at_present

    return simulation_volume, volume_differences

def find_last_glacial_maxima_area(simulation_number, utm_crs, start_lgm_range, end_lgm_range, time_step):
    """
    Loops through the LGM range and compares the extent area (km^2), returning the year containing the max.
    """
    lgm_range_areas = {}

    for lgm_year_step in range(start_lgm_range, end_lgm_range+1, time_step):
        lgm_year_filename = convert_year_to_filename(lgm_year_step)
        time_step_extent = load_spesific_calibration_simulation(simulation_number, lgm_year_filename)
        time_step_area = time_step_extent.to_crs(utm_crs).area_km2.sum() # km^2    
        lgm_range_areas[lgm_year_step] = time_step_area

    lgm_year = max(lgm_range_areas, key=lgm_range_areas.get)
    max_area = lgm_range_areas[lgm_year]

    print(f"year: {lgm_year}, and area: {max_area}")

    return max_area, lgm_year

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

def print_table_to_terminal(headers: List[str], rows: List[List[str]], format_columns: List[int] = None):
    """
    Print a formatted table to terminal.
    
    Args:
        headers: Column headers
        rows: Data rows
        format_columns: List of column indices to format as floats (0-based). 
                       None means format all columns.
    """
    
    # Calculate column widths
    all_rows = [headers] + rows
    col_widths = []
    for col_idx in range(len(headers)):
        max_width = max(len(row[col_idx]) for row in all_rows)
        col_widths.append(max_width)
    
    # Create separator line
    separator = "|" + "|".join("-" * (width + 2) for width in col_widths) + "|"
    
    # Print table
    print("\n" + separator)
    
    # Print headers
    header_row = "|"
    for i, header in enumerate(headers):
        header_row += f" {header:<{col_widths[i]}} |"
    print(header_row)
    print(separator)
    
    # Print data rows
    for row in rows:
        data_row = "|"
        for i, cell in enumerate(row):
            # Only format if this column is in format_columns
            if format_columns and i in format_columns:
                try:
                    formatted_cell = f"{float(cell):.1f}"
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
