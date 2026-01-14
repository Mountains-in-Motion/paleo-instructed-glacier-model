#!/usr/bin/env python3
"""
Script to extract parameter values from top-ranked simulations and create a markdown table.

Usage: python parameter_table_extract.py <validation_ranking_folder> <simulation_ensemble_folder>
Example: python parameter_table_extract.py caucasus_calibration_rankings/ /path/to/simulations/
"""

import sys
import os
import pandas as pd
import json
import glob
from pathlib import Path


def find_ranking_csv(validation_dir):
    """Find the summary rankings CSV file."""
    pattern = os.path.join(validation_dir, "*summary_rankings.csv")
    csv_files = glob.glob(pattern)
    if not csv_files:
        raise FileNotFoundError(f"No summary rankings CSV found in {validation_dir}")
    return csv_files[0]


def get_top_simulations(csv_file, n=5):
    """Get the top N simulation numbers from the ranking CSV."""
    df = pd.read_csv(csv_file)
    return df['Simulation'].head(n).tolist()


def find_simulation_json(simulation_dir, sim_number):
    """Find the JSON file for a specific simulation number."""
    
    # First try to find directories that contain this simulation number
    potential_dirs = []
    
    # Look for directories with the simulation number
    for item in os.listdir(simulation_dir):
        item_path = os.path.join(simulation_dir, item)
        if os.path.isdir(item_path):
            # Check if this directory actually corresponds to this simulation number
            # Be very precise: the sim number should be at the very end after underscore
            if item.endswith(f"_{sim_number}"):
                potential_dirs.append(item_path)
            # Also check if it ends with the simulation number and is followed by non-digit or end
            elif item.endswith(str(sim_number)):
                # Make sure it's not part of a larger number
                # Check what comes before the sim_number
                idx = item.rfind(str(sim_number))
                if idx > 0 and item[idx-1] == '_':
                    # Check if there are any digits after our sim_number
                    after_idx = idx + len(str(sim_number))
                    if after_idx == len(item):  # It's at the end
                        potential_dirs.append(item_path)
    
    # For each potential directory, look for JSON files
    for sim_dir in potential_dirs:
        # Look in common subdirectories and file patterns
        json_candidates = [
            os.path.join(sim_dir, "params.json"),
            os.path.join(sim_dir, "results", f"*{sim_number}_result"),
            os.path.join(sim_dir, "results", f"*calibration_{sim_number}_result"),
            os.path.join(sim_dir, f"*{sim_number}_result"),
            os.path.join(sim_dir, f"*calibration_{sim_number}_result"),
        ]
        
        for pattern in json_candidates:
            if os.path.exists(pattern) and pattern.endswith('.json'):
                return pattern
            elif '*' in pattern:
                matches = glob.glob(pattern)
                for match in matches:
                    if os.path.isfile(match):
                        # Check if this file contains JSON content
                        try:
                            with open(match, 'r') as f:
                                content = f.read().strip()
                                if content.startswith('{') and '"' in content:
                                    return match
                        except Exception:
                            continue
            elif os.path.exists(pattern):
                # Check if this file (without .json extension) contains JSON content
                try:
                    with open(pattern, 'r') as f:
                        content = f.read().strip()
                        if content.startswith('{') and '"' in content:
                            return pattern
                except Exception:
                    continue
    
    # Fallback: more aggressive search
    glob_patterns = [
        os.path.join(simulation_dir, f"*{sim_number}*", "**", "*"),
        os.path.join(simulation_dir, f"*{sim_number}*"),
    ]
    
    for pattern in glob_patterns:
        matches = glob.glob(pattern, recursive=True)
        for match in matches:
            if os.path.isfile(match) and not match.endswith('.json'):
                # Check if this file contains JSON-like content
                try:
                    with open(match, 'r') as f:
                        content = f.read().strip()
                        if content.startswith('{') and '"' in content:
                            print(f"Debug: Found JSON-like file for sim {sim_number} at: {match}")
                            return match
                except Exception:
                    continue
    
    return None


def extract_parameter(json_file, param_name):
    """Extract a specific parameter from a JSON file."""
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
        return data.get(param_name, "N/A")
    except Exception as e:
        print(f"Error reading {json_file}: {e}")
        return "ERROR"


def get_all_parameter_values(simulation_dir, param_name):
    """Get all values of a parameter from all JSON files in the simulation directory."""
    values = []
    files_checked = 0
    files_with_param = 0
    
    # Find all JSON files recursively
    json_files = glob.glob(os.path.join(simulation_dir, "**", "*.json"), recursive=True)
    
    for json_file in json_files:
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
                files_checked += 1
                if param_name in data:
                    val = data[param_name]
                    if isinstance(val, (int, float)):
                        values.append(val)
                        files_with_param += 1
        except Exception:
            continue
    
    
    return values


def format_value(value, param_name=None):
    """Format parameter value for display."""
    if value == "N/A" or value == "ERROR":
        return value
    if isinstance(value, float):
        # Use 4 decimals for sliding coefficient, 3 for others
        if param_name == "iflo_init_slidingco":
            return f"{value:.4f}"
        else:
            return f"{value:.3f}"
    return str(value)


def create_markdown_table(validation_dir, simulation_dir):
    """Create the markdown table with parameter values."""
    
    # Parameters to extract
    parameters = [
        "polar_amplification_adjustment",
        "LGM_precip_adjustment", 
        "iflo_init_slidingco",
        "smb_melt_factors_calibration"
    ]
    
    # Get ranking CSV and top simulations
    csv_file = find_ranking_csv(validation_dir)
    top_sims = get_top_simulations(csv_file, 5)
    
    print(f"Top 5 simulations from {os.path.basename(csv_file)}: {top_sims}")
    print()
    
    # Build the table data
    table_data = []
    
    for param in parameters:
        row = [param]
        
        # Get values for ranks 1-5
        for i, sim_num in enumerate(top_sims, 1):
            json_file = find_simulation_json(simulation_dir, sim_num)
            if json_file:
                value = extract_parameter(json_file, param)
                row.append(format_value(value, param))
            else:
                row.append("FILE_NOT_FOUND")
        
        # Get min and max values from all simulations
        all_values = get_all_parameter_values(simulation_dir, param)
        if all_values:
            min_val = format_value(min(all_values), param)
            max_val = format_value(max(all_values), param)
        else:
            min_val = "N/A"
            max_val = "N/A"
        
        row.extend([min_val, max_val])
        table_data.append(row)
    
    # Create markdown table
    headers = ["Parameter", "Rank 1", "Rank 2", "Rank 3", "Rank 4", "Rank 5", "Min", "Max"]
    
    # Print markdown table
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")
    
    for row in table_data:
        print("| " + " | ".join(row) + " |")


def main():
    if len(sys.argv) != 3:
        print("Usage: python parameter_table_extract.py <validation_ranking_folder> <simulation_ensemble_folder>")
        print("Example: python parameter_table_extract.py caucasus_calibration_rankings/ /path/to/simulations/")
        sys.exit(1)
    
    validation_dir = sys.argv[1]
    simulation_dir = sys.argv[2]
    
    if not os.path.isdir(validation_dir):
        print(f"Error: Validation directory '{validation_dir}' does not exist")
        sys.exit(1)
        
    if not os.path.isdir(simulation_dir):
        print(f"Error: Simulation directory '{simulation_dir}' does not exist")
        sys.exit(1)
    
    try:
        create_markdown_table(validation_dir, simulation_dir)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
