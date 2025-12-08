#!/bin/bash

# SET PARAMETER VALUES
lgm_precip=(0.3 0.4 0.5)
iflo_sliding=(0.0225 0.45 0.09)
smb_melt=(1.3 1.4 1.5)
polar_amplification_adjustment=(0.35)

# Check if required arguments are provided
if [ $# -lt 1 ]; then
    echo "REMEMBER TO SPECIFY PARAMETER VALUES IN THE SCRIPT BEFORE RUNNING"
    echo "Usage: $0 <target_directory_name>"
    echo "Example: $0 central_andes_north_simple"
    echo "This will create calibration folders based on the specified directory in run/"
    echo "with the specified parameters from the top of the script"
    exit 1
fi

# Get the target directory name and polar amplification from command line arguments
TARGET_DIR="$1"
TARGET_DIR_NAME=$(basename "$TARGET_DIR")

# Set paths relative to script location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IGM_RUN_DIR="$SCRIPT_DIR/../../run"
SOURCE_PATH="$IGM_RUN_DIR/$TARGET_DIR"

# Check if source directory exists
if [ ! -d "$SOURCE_PATH" ]; then
    echo "Error: Source directory '$SOURCE_PATH' does not exist"
    echo "Available directories in run:"
    ls -1 "$IGM_RUN_DIR" 2>/dev/null || echo "run directory not found"
    exit 1
fi


# Load lapse rate from data/localised_lapse_rate.txt file
if [ -f "$SOURCE_PATH/data/localised_lapse_rate.txt" ]; then
    lapserate=$(cat "$SOURCE_PATH/data/localised_lapse_rate.txt")
    echo "Loaded lapse rate: $lapserate from $TARGET_DIR/data/localised_lapse_rate.txt"
else
    lapserate=-0.0065
    echo "Warning: $TARGET_DIR/data/localised_lapse_rate.txt not found, using default lapse rate: $lapserate"
fi

# Change to run directory for operations
cd "$IGM_RUN_DIR"

# Check if ensemble directory exists
ENSEMBLE_DIR="${TARGET_DIR_NAME}_full_calibration_ensemble"

if [ -d "$ENSEMBLE_DIR" ]; then
    echo "Ensemble directory '$ENSEMBLE_DIR' already exists."
    echo "This directory contains existing calibration folders."
    echo ""
    read -p "Do you want to continue and add new parameter combinations? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Operation cancelled."
        exit 0
    fi
    
    # Find the highest existing folder number to continue numbering
    cd "$ENSEMBLE_DIR"
    counter=$(find . -maxdepth 1 -name "${TARGET_DIR_NAME}_full_calibration_*" -type d | \
              sed "s|./${TARGET_DIR_NAME}_full_calibration_||" | \
              sort -n | tail -1)
    
    if [ -z "$counter" ]; then
        counter=0
    fi
    
    # Start from next number
    counter=$((counter + 1))
    echo "Continuing from folder number: $counter"
else
    # Create new ensemble directory
    mkdir "$ENSEMBLE_DIR"
    cd "$ENSEMBLE_DIR"
    counter=1
    echo "Created new ensemble directory: $ENSEMBLE_DIR"
fi


# Calculate total parameter combinations for this run
current_combinations=$((${#lgm_precip[@]} * ${#iflo_sliding[@]} * ${#smb_melt[@]}))

# Calculate starting and ending folder numbers for SLURM array
start_folder=$counter
end_folder=$((counter + current_combinations - 1))

# Make a submit slurm sbatch array file
cat << EOF > submit_full_calibration_${TARGET_DIR_NAME}.sh
#!/bin/bash
#SBATCH --account=nn12060k
#SBATCH --job-name=full_${TARGET_DIR_NAME}
#SBATCH --partition=accel
#SBATCH --gpus=1
#SBATCH --cpus-per-gpu=4
#SBATCH --array=${start_folder}-${end_folder}
#SBATCH --time=100:00:00
#SBATCH --mem=8G
#SBATCH --output=/cluster/home/sjurb/logs/${TARGET_DIR_NAME}_full_calibration/simulation_%A_%a.out
#SBATCH --error=/cluster/home/sjurb/logs/${TARGET_DIR_NAME}_full_calibration/simulation_%A_%a.err

module purge
module load Anaconda3/2022.10
module load CUDA/12.1.1

# Re-initialize conda for this session
eval "\$(conda shell.bash hook)"
conda activate glacier-simulation

export OMP_NUM_THREADS=\$SLURM_CPUS_PER_GPU

# go to next job directory
cd \${SLURM_SUBMIT_DIR}/${TARGET_DIR_NAME}_full_calibration_\${SLURM_ARRAY_TASK_ID}


echo "Working in: \$(pwd)"
echo "now processing task id:  \${SLURM_ARRAY_TASK_ID}"

# Run the simulation job
./sigma_igm.sh

echo "Task \${SLURM_ARRAY_TASK_ID} completed successfully"
EOF

echo "SLURM submission script updated for folders ${start_folder}-${end_folder}"



# Generate all combinations
for lgm in "${lgm_precip[@]}"; do
    for iflo in "${iflo_sliding[@]}"; do
        for smb in "${smb_melt[@]}"; do
            # Create directory with preserved symlinks, excluding result_links/
            CALIBRATION_DIR="${TARGET_DIR_NAME}_full_calibration_$counter"
            cp -a "../$TARGET_DIR" "$CALIBRATION_DIR"
            rm -rf "$CALIBRATION_DIR/result_links"
            rm -rf "$CALIBRATION_DIR/results"
            
            # Fix symlinks - they need an extra ../ since we're now one directory deeper
            find "$CALIBRATION_DIR" -type l | while read -r symlink; do
                target=$(readlink "$symlink")
                if [[ "$target" == ../../* ]]; then
                    # Remove the symlink and create a new one with updated path
                    rm "$symlink"
                    ln -s "../$target" "$symlink"
                fi
            done

            # Update params.json with current parameter combination
            cat > "$CALIBRATION_DIR/params.json" << EOF
{
  "modules_preproc": [
    "load_ncdf"
  ],
  "modules_process": ["simplified_glacial_index_clim",
                      "paleo_smb",
                      "iceflow",
                      "time",
                      "thk",
                      "vert_flow",
                      "avalanche"
                     ],
  "modules_postproc": ["write_ncdf",
                       "write_tif",
                       "write_ts",
                       "print_info",
                       "print_comp"
                      ],
  "lncd_input_file": "data/topography.nc",
  "delta_temperature_file" : "dT_epica.nc",
   "wncd_vars_to_save": [
    "topg",
    "thk",
    "smb",
    "meantemp",
    "meanprec",
    "velbase_mag", 
    "velsurf_mag"
  ],
  "wtif_vars_to_save": [
   "thk"
  ],
  "time_start": -140000.0,
  "time_end": 2000.0,
  "time_save": 100.0,
  "LGM_precip_adjustment" : $lgm,
  "iflo_init_slidingco" : $iflo,
  "smb_melt_factors_calibration": $smb,
  "polar_amplification_adjustment" : $polar_amplification_adjustment,
  "temp_default_gradient": $lapserate
}
EOF
            
            echo "Created $CALIBRATION_DIR with LGM_precip=$lgm, iflo_sliding=$iflo, smb_melt=$smb, polar_amp=$polar_amplification_adjustment"
            ((counter++))
        done
    done
done

echo "Successfully created $current_combinations new calibration directories (folders ${start_folder}-${end_folder})"
