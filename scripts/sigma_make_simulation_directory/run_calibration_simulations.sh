#!/bin/bash

# Check if folder base name argument is provided
if [ $# -eq 0 ]; then
    echo "Usage: $0 <calibration_folder_base_name>"
    echo "Example: $0 central_andes_north_calibration"
    echo "Example: $0 caucaus_sub_ice_test_calibration"
    echo "This will run simulations in folders named {base_name}_1, {base_name}_2, etc."
    exit 1
fi

# Get the folder base name from command line argument
FOLDER_BASE="$1"

# Set paths relative to script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IGM_RUN_DIR="$SCRIPT_DIR/../../igm_run"

# Change to igm_run directory
cd "$IGM_RUN_DIR"

# Count how many calibration folders exist
total_folders=0
for i in {1..100}; do  # Check up to 100 folders
    if [ -d "${FOLDER_BASE}_$i" ]; then
        total_folders=$i
    else
        break
    fi
done

if [ $total_folders -eq 0 ]; then
    echo "ERROR: No calibration folders found with base name '$FOLDER_BASE'"
    echo "Looking for folders like: ${FOLDER_BASE}_1, ${FOLDER_BASE}_2, etc."
    echo "Available directories in igm_run:"
    ls -1d *calibration* 2>/dev/null || echo "No calibration directories found"
    exit 1
fi

# Create log file name with folder base name
LOG_FILE="${FOLDER_BASE}_runs.log"

# Function to log messages (both to console and log file)
log_message() {
    echo "$1" | tee -a "$LOG_FILE"
}

# Initialize log file
echo "Calibration run started at: $(date)" > "$LOG_FILE"
echo "======================================" >> "$LOG_FILE"

log_message "Starting calibration simulations for: $FOLDER_BASE"
log_message "Found $total_folders simulation folders to run."
log_message "Press Ctrl+C to abort at any time."
log_message ""

# Loop through all calibration folders
for i in $(seq 1 $total_folders); do
    folder_name="${FOLDER_BASE}_$i"
    
    if [ -d "$folder_name" ]; then
        log_message "=== Running simulation $i/$total_folders in $folder_name ==="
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
        
        # Return to igm_run directory
        cd "$IGM_RUN_DIR"
        log_message ""
    else
        log_message "ERROR: Directory $folder_name not found!"
    fi
done

log_message "All calibration simulations completed at: $(date)"
