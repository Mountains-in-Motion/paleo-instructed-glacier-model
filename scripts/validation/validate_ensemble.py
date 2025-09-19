import geopandas as gpd
import pandas as pd
import csv
from typing import Dict, List, Any
from pyproj import CRS



# CHANGE THESE PER VALIDATION:
# OUTPUT_NAME="albertine_rift_ruwenzori"
# VALIDATION_BASE_PATH="../../data/validation/8_albertine_rift/"
# CURRENT_ENSEMBLE_NAME="albertine_rift_ruwenzori_calibration" # the folder name used in the `igm_run/` directory 
# BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/8_albertine_rift/albertine_rift_ruwenzori_bb.shp" # full path to the bounding box

OUTPUT_NAME="east_african_rift"
VALIDATION_BASE_PATH="../../data/validation/4_east_aftican_rift/"
CURRENT_ENSEMBLE_NAME="east_african_rift_calibration" # the folder name used in the `igm_run/` directory 
BOUNDING_BOX_PATH= "../../data/raw/location_boundaries/4_east_african_rift/east_african_rift_full_bb.shp" # full path to the bounding box

# Specify the local LGM time 
LOCAL_LGM_TIME = -21000
LOCAL_PRESENT_DAY_TIME = 2000

# Keep these as is:
CALIBRATION_ENSEMBLE_BASE_PATH="../../igm_run/"
LGM_VALIDATION_PATH = VALIDATION_BASE_PATH + "lgm_validation.shp"
PRESENT_DAY_VALIDATION_PATH = VALIDATION_BASE_PATH + "present_day_validation.shp"
PRESENT_DAY_VOLUME_PATH = VALIDATION_BASE_PATH + "present_day_volume_km3.txt"



# This method loads a specific shapefile from a linked directory (default paleo IGM result saving directory)
def load_spesific_calibration_simulation(calibration_number, lgm_time_filename):
    # calibration number must be converted to two digit string (e.g. "08")
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    return gpd.read_file(CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + '/result_links/' + ensemble_path + '_result' + '/ice_extent_shape_files/' + lgm_time_filename + '.shp')

# This method loads a csv file from the spesific result (calibration number) spesified
def get_spesific_calibration_present_day_volume(calibration_number, year=2000):
    # calibration number must be converted to two digit string (e.g. "08")
    ensemble_path = CURRENT_ENSEMBLE_NAME + '_' + calibration_number 
    result_csv_path = CALIBRATION_ENSEMBLE_BASE_PATH + ensemble_path + '/result_links/' + ensemble_path + '_result' + '/glacier_extent_and_volume.csv'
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

def main():
    """
    This script takes a data paths variables as constants and produces a ranked (wheighted) list of simulations in a calibration ensemble for Paleo IGM.

    """
  
    # convert times to file name convention:
    lgm_time_filename = convert_year_to_filename(LOCAL_LGM_TIME)
    present_day_filename = convert_year_to_filename(LOCAL_PRESENT_DAY_TIME)

    print(f"Checking the filenames. LGM extent file: {lgm_time_filename}, and present day extent file: {present_day_filename}.")

    # ---- Loading validation data 
    # load files from calibration ensemble
    bounding_box = gpd.read_file(BOUNDING_BOX_PATH)
    validation_present_day = gpd.read_file(PRESENT_DAY_VALIDATION_PATH)
    validation_lgm = gpd.read_file(LGM_VALIDATION_PATH)

    # Get the UTM projection of the validation data and the 
    local_mountain_range_utm_crs = get_utm_crs(validation_lgm)

    # ---- Run validation methods to get indevidual ranked lists
    
    # Validate method 1: Area Difference
    list_area_difference_lgm = validate_area_difference(lgm_time_filename, validation_lgm, local_mountain_range_utm_crs)
    list_area_difference_present_day = validate_area_difference(present_day_filename, validation_present_day, local_mountain_range_utm_crs)
    combined_area_difference = combine_by_average_value(list_area_difference_lgm, list_area_difference_present_day, reverse_order=False)
    averaged_area_difference = average_score_dicts(list_area_difference_lgm, list_area_difference_present_day)

    print("Combinded area difference Rankings:")
    print_ranking_table(list_area_difference_lgm, list_area_difference_present_day, higher_is_better=False)
    print(combined_area_difference) 

    # Validate method 2: Confusion Matrix 
    print("\nNext method:\n")
    lgm_scores, lgm_correct_presence_km2, lgm_overestimation_km2, lgm_underestiation_km2, lgm_correct_absence_km2 = validate_confusion_matrix(lgm_time_filename, validation_lgm, bounding_box, local_mountain_range_utm_crs) 
    present_day_scores, present_day_correct_presence_km2, present_day_overestimation_km2, present_day_underestiation_km2, present_day_correct_absence_km2 = validate_confusion_matrix(present_day_filename, validation_present_day, bounding_box, local_mountain_range_utm_crs) 
    combined_confusion_matrix_score = combine_by_average_value(lgm_scores, present_day_scores, reverse_order=True)
    averaged_confusion_matrix_score = average_score_dicts(lgm_scores, present_day_scores)

    print("Combinded Confusion Matrix Rankings:")
    print_ranking_table(lgm_scores,present_day_scores, higher_is_better=True)
    print(combined_confusion_matrix_score)

    # Validate method 3: Volume
    print("\nNext method:\n")
    simulation_volumes, volume_differences = validate_volume_difference()
    volume_differences_list = combine_by_average_value(volume_differences, volume_differences, reverse_order=False)

    print("Volume Difference Rankings:")
    print_ranking_table(volume_differences, volume_differences, higher_is_better=False)
    print(volume_differences)

    # Quick test dictionary to print the validtion volume in the result table
    validation_volume_value = get_mountain_range_validation_volume()
    print(f"VALIDATION VOLUME ------------------------------------------------------------------ {validation_volume_value}")
    validation_dict = {str(i): validation_volume_value for i in range(1, 28)}
    print(validation_dict)



    # --- Calculate weighted ranked list (e.g. 0.2 area diff, 0.7 confusion matrix, 0.1 volume)
    final_ranked_list = combine_weighted_three(combined_area_difference, combined_confusion_matrix_score, volume_differences_list, weight1=0.2, weight2=0.3, weight3=0.5)

    print(f"Final ranked list: {final_ranked_list}")

    # Output and print summary validation table
    create_summary_validation_table(
            dict1=averaged_area_difference,
            dict2=averaged_confusion_matrix_score,
            dict3=volume_differences,
            ranking=final_ranked_list,
            csv_filename=OUTPUT_NAME+"_summary_rankings.csv",
            dict1_name="Area Difference (mean km^2 LGM/Present)",
            dict2_name="Confusion Matrix (mean % score LGM/Present)",
            dict3_name="Volume Difference (km^3)"
    )

    # Output and print a volume summary
    create_full_validation_table(
            dict1=averaged_area_difference,
            dict2=averaged_confusion_matrix_score,
            dict3=volume_differences,
            dict4=simulation_volumes,
            dict5=validation_dict,
            ranking=final_ranked_list,
            csv_filename=OUTPUT_NAME+"_summary_volume_rankings.csv",
            dict1_name="Area Difference (mean km^2 LGM/Present)",
            dict2_name="Confusion Matrix (mean % score LGM/Present)",
            dict3_name="Volume Difference (km^3)",
            dict4_name="Simulated Volume (km^3)",
            dict5_name="Validation Volume (km^3)"
    )
    create_full_validation_table(
            dict1=list_area_difference_lgm,
            dict2=list_area_difference_present_day,
            dict3=lgm_scores,
            dict4=present_day_scores,
            dict5=volume_differences,
            ranking=final_ranked_list,
            csv_filename=OUTPUT_NAME+"_full_rankings.csv",
            dict1_name="Area Difference LGM (km^2)",
            dict2_name="Area Difference Present Day (km^2)",
            dict3_name="Confusion Matrix LGM (% score)",
            dict4_name="Confusion Matrix Present Day (% score)",
            dict5_name="Volume Difference (km^3)"
    )

    create_full_validation_table(
            dict1=lgm_scores,
            dict2=lgm_overestimation_km2,
            dict3=lgm_underestiation_km2,
            dict4=lgm_correct_presence_km2,
            dict5=lgm_correct_absence_km2,
            ranking=final_ranked_list,
            csv_filename=OUTPUT_NAME+"_lgm_confusion_detail_rankings.csv",
            dict1_name="LGM Confusion Matrix (%) Score",
            dict2_name="LGM Overestimation (km^2)",
            dict3_name="LGM Underestimation (km^2)",
            dict4_name="LGM Correct Presence (km^2)",
            dict5_name="LGM Correct Absence (km^2)"
    )
    
    create_full_validation_table(
            dict1=present_day_scores,
            dict2=present_day_overestimation_km2,
            dict3=present_day_underestiation_km2,
            dict4=present_day_correct_presence_km2,
            dict5=present_day_correct_absence_km2,
            ranking=final_ranked_list,
            csv_filename=OUTPUT_NAME+"_present_day_confusion_detail_rankings.csv",
            dict1_name="Present Day Confusion Matrix (%) Score",
            dict2_name="Present Day Overestimation (km^2)",
            dict3_name="Present Day Underestimation (km^2)",
            dict4_name="Present Day Correct Presence (km^2)",
            dict5_name="Present Day Correct Absence (km^2)"
    )

def validate_area_difference(simulation_filename, validation_data, utm_crs):
    area_differences = {}
    validation_area = validation_data.to_crs(utm_crs).area.sum()/1_000_000 # km^2 

    print("Performing area difference validation...")
    print(f"Validation area {validation_area} km^2")

    # Loops through every calibration simulation directory and loads the spesific simulation year shape file for comparison
    for simulation_index in range(1, 28):
        simulation_number = str(simulation_index)
        simulation_extent = load_spesific_calibration_simulation(simulation_number, simulation_filename)
        simulation_area = simulation_extent.to_crs(utm_crs).area_km2.sum() # km^2    

        #print(f"The area of data is {simulation_area}.")

        # compare area to validation data
        area_difference = abs(simulation_area - validation_area)
        area_differences[simulation_number] = area_difference

    return area_differences

def validate_confusion_matrix(simulation_filename, validation_shape, bounding_box, utm_crs):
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


def create_summary_validation_table(dict1: Dict, dict2: Dict, dict3: Dict, ranking: List, 
                          csv_filename: str = "simulation_results.csv",
                          dict1_name: str = "Dict1", dict2_name: str = "Dict2", dict3_name: str = "Dict3"):
    """
    Create a table from three dictionaries and a ranking list.
    
    Args:
        dict1, dict2, dict3: Dictionaries with simulation numbers as keys
        ranking: List of simulation numbers in desired order
        csv_filename: Name for the output CSV file
        dict1_name, dict2_name, dict3_name: Column headers for the dictionaries
    """
    
    # Prepare headers
    headers = ["Simulation", dict1_name, dict2_name, dict3_name]
    
    # Prepare data rows
    rows = []
    for sim in ranking:
        row = [
            str(sim),
            str(dict1.get(sim, "N/A")),
            str(dict2.get(sim, "N/A")),
            str(dict3.get(sim, "N/A"))
        ]
        rows.append(row)
    
    # Print table to terminal
    print_table_to_terminal(headers, rows)
    
    # Save to CSV
    save_table_to_csv(headers, rows, csv_filename)
    
    print(f"\nTable saved to '{csv_filename}'")

def create_full_validation_table(dict1: Dict, dict2: Dict, dict3: Dict, dict4: Dict, dict5: Dict, ranking: List, 
                          csv_filename: str = "full_validation_results.csv",
                          dict1_name: str = "Dict1", dict2_name: str = "Dict2", dict3_name: str = "Dict3",
                          dict4_name: str = "Dict4", dict5_name: str = "Dict5"):
    """
    Create a table from five dictionaries and a ranking list.
    
    Args:
        dict1, dict2, dict3, dict4, dict5: Dictionaries with simulation numbers as keys
        ranking: List of simulation numbers in desired order
        csv_filename: Name for the output CSV file
        dict1_name, dict2_name, dict3_name, dict4_name, dict5_name: Column headers for the dictionaries
    """
    
    # Prepare headers
    headers = ["Simulation", dict1_name, dict2_name, dict3_name, dict4_name, dict5_name]
    
    # Prepare data rows
    rows = []
    for sim in ranking:
        row = [
            str(sim),
            str(dict1.get(sim, "N/A")),
            str(dict2.get(sim, "N/A")),
            str(dict3.get(sim, "N/A")),
            str(dict4.get(sim, "N/A")),
            str(dict5.get(sim, "N/A"))
        ]
        rows.append(row)
    
    # Print table to terminal
    print_table_to_terminal(headers, rows)
    
    # Save to CSV
    save_table_to_csv(headers, rows, csv_filename)
    
    print(f"\nTable saved to '{csv_filename}'")

def print_table_to_terminal(headers: List[str], rows: List[List[str]]):
    """Print a formatted table to terminal."""
    
    # Calculate column widths
    all_rows = [headers] + rows
    col_widths = []
    for col_idx in range(len(headers)):
        max_width = max(len(row[col_idx]) for row in all_rows)
        col_widths.append(max_width)
    
    # Create separator line
    separator = "+" + "+".join("-" * (width + 2) for width in col_widths) + "+"
    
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
            data_row += f" {cell:<{col_widths[i]}} |"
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
