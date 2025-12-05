#!/bin/bash

# Check if directory path argument is provided
if [ $# -eq 0 ]; then
    echo "Usage: $0 <path_to_calibration_directory>"
    echo "Example: $0 ../../igm_run/pyrenees_pre_calibration_ensemble"
    echo "Example: $0 /absolute/path/to/calibration/directory"
    echo "This will run simulations in all numbered subdirectories within the specified directory."
    exit 1
fi

# Get the directory path from command line argument
CALIBRATION_DIR="$1"

# Set paths relative to script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Convert relative path to absolute path if needed
if [[ "$CALIBRATION_DIR" != /* ]]; then
    CALIBRATION_DIR="$SCRIPT_DIR/$CALIBRATION_DIR"
fi

# Check if the directory exists
if [ ! -d "$CALIBRATION_DIR" ]; then
    echo "ERROR: Directory '$CALIBRATION_DIR' does not exist."
    exit 1
fi

# Change to calibration directory
cd "$CALIBRATION_DIR"

# Get the base name from the directory path for folder naming
DIR_BASENAME=$(basename "$CALIBRATION_DIR")

# Auto-detect the subdirectory naming pattern
# Look for directories that end with _1, _2, etc.
FOLDER_BASE=""
total_folders=0

# Find all directories that match the pattern *_[number]
for dir in */; do
    if [[ -d "$dir" ]]; then
        dir_name=$(basename "$dir")
        if [[ "$dir_name" =~ ^(.+)_([0-9]+)$ ]]; then
            base_name="${BASH_REMATCH[1]}"
            number="${BASH_REMATCH[2]}"
            
            # If this is the first match, set the base name
            if [ -z "$FOLDER_BASE" ]; then
                FOLDER_BASE="$base_name"
            fi
            
            # Only count if it matches our detected base name
            if [ "$base_name" = "$FOLDER_BASE" ]; then
                if [ "$number" -gt "$total_folders" ]; then
                    total_folders="$number"
                fi
            fi
        fi
    fi
done

if [ $total_folders -eq 0 ]; then
    echo "ERROR: No numbered subdirectories found in '$CALIBRATION_DIR'"
    echo "Looking for subdirectories with pattern: {base_name}_1, {base_name}_2, etc."
    echo "Available subdirectories:"
    ls -1d */ 2>/dev/null || echo "No subdirectories found"
    exit 1
fi

# Create a list of all existing numbered directories
existing_folders=()
for i in $(seq 1 $total_folders); do
    folder_name="${FOLDER_BASE}_$i"
    if [ -d "$folder_name" ]; then
        existing_folders+=("$i")
    fi
done

echo "Auto-detected base name: '$FOLDER_BASE' with ${#existing_folders[@]} existing numbered subdirectories"

# Create log file name with directory base name
LOG_FILE="${DIR_BASENAME}_runs.log"

# Function to log messages (both to console and log file)
log_message() {
    echo "$1" | tee -a "$LOG_FILE"
}

# Initialize log file
echo "Calibration run started at: $(date)" > "$LOG_FILE"
echo "======================================" >> "$LOG_FILE"

log_message "Starting calibration simulations in: $CALIBRATION_DIR"
log_message "Found ${#existing_folders[@]} simulation folders to run."
log_message "Press Ctrl+C to abort at any time."
log_message ""

# Loop through all existing calibration folders
for i in "${existing_folders[@]}"; do
    folder_name="${FOLDER_BASE}_$i"
    folder_index=$(printf "%d" "$i")
    total_existing=${#existing_folders[@]}
    current_pos=0
    for j in "${!existing_folders[@]}"; do
        if [ "${existing_folders[$j]}" = "$i" ]; then
            current_pos=$((j + 1))
            break
        fi
    done
    
    if [ -d "$folder_name" ]; then
        log_message "=== Running simulation $current_pos/$total_existing in $folder_name ==="
        log_message "Started at: $(date)"
        
        # Change to the calibration directory
        cd "$folder_name"
        
        # Check if paleo_igm.sh exists and is executable
        if [ -x "./paleo_igm.sh" ]; then
            # Run the simulation and wait for it to complete
            ./paleo_igm.sh
            exit_code=$?
            
            # Check if simulation completed successfully
            if [ $exit_code -eq 0 ]; then
                log_message "Simulation $i completed successfully at: $(date)"
            else
                log_message "WARNING: Simulation $i failed with exit code $exit_code at: $(date)"
                log_message "Continuing with next simulation..."
            fi
        else
            log_message "ERROR: paleo_igm.sh not found or not executable in $folder_name"
        fi
        
        # Return to calibration directory
        cd "$CALIBRATION_DIR"
        log_message ""
    else
        log_message "ERROR: Directory $folder_name not found!"
    fi
done

log_message "All calibration simulations completed at: $(date)"
