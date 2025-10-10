#!/bin/bash

# SET PARAMETER VALUES
lgm_precip_values=(0.3 0.4 0.5)
paf_values=(0.45 0.5 0.55)
smb_melt_values=(1.2)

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
echo "Using source path: $SOURCE_PATH"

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

# Counter for folder numbering
counter=1

# Change to run directory for operations
cd "$IGM_RUN_DIR"

# Make ensemble directory and cd
ENSEMBLE_DIR="${TARGET_DIR_NAME}_pre_calibration_ensemble"
mkdir "$ENSEMBLE_DIR"
cd "$ENSEMBLE_DIR"

# Make a submit slurm sbatch array file
cat << EOF > submit_pre_calibration_${TARGET_DIR_NAME}.sh
#!/bin/bash
#SBATCH --account=nn12060k
#SBATCH --job-name=pre_calibration_${TARGET_DIR_NAME}
#SBATCH --partition=accel
#SBATCH --gpus=1
#SBATCH --cpus-per-gpu=4
#SBATCH --array=1-9
#SBATCH --time=8:00:00
#SBATCH --mem=8G
#SBATCH --output=\$SLURM_SUBMIT_DIR/logs/job_%A_%a.out
#SBATCH --error=\$SLURM_SUBMIT_DIR/logs/job_%A_%a.err

module purge
module load Anaconda3/2022.10
module load CUDA/12.1.1

# Re-initialize conda for this session
eval "\$(conda shell.bash hook)"
conda activate glacier-simulation

export OMP_NUM_THREADS=\$SLURM_CPUS_PER_GPU

# Create logs directory in project area
mkdir -p \${SLURM_SUBMIT_DIR}/logs

# go to next job directory
cd \${SLURM_SUBMIT_DIR}/${TARGET_DIR_NAME}_pre_calibration_\${SLURM_ARRAY_TASK_ID}

echo "Working in: \$(pwd)"
echo "now processing task id:  \${SLURM_ARRAY_TASK_ID}"

# Run the simulation job
./sigma_igm.sh

echo "Task \${SLURM_ARRAY_TASK_ID} completed successfully"
EOF

# Generate all combinations
for lgm in "${lgm_precip_values[@]}"; do
    for paf in "${paf_values[@]}"; do
        for smb in "${smb_melt_values[@]}"; do
            # Create directory with preserved symlinks, excluding result_links/
            CALIBRATION_DIR="${TARGET_DIR_NAME}_pre_calibration_$counter"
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
    "velbar_mag", 
    "velsurf_mag",
    "uvelsurf",
    "vvelsurf",
    "wvelsurf"
  ],
   "wtif_vars_to_save": [
    "thk"
   ],
  "time_start": -30000.0,
  "time_end": -24000.0,
  "time_save": 1000.0,
  "LGM_precip_adjustment" : $lgm,
  "iflo_init_slidingco" : 0.0225,
  "smb_melt_factors_calibration": $smb,
  "polar_amplification_adjustment" : $paf,
  "temp_default_gradient": $lapserate,
  "precipitation_scaling": 1,
  "temperature_scaling": 1 
}
EOF
            
            echo "Created $CALIBRATION_DIR with LGM_precip=$lgm, smb_melt=$smb, polar_amp=$paf"
            ((counter++))
        done
    done
done

# Create cleanup script
CLEANUP_SCRIPT="clean_${TARGET_DIR_NAME}_pre_calibration.sh"
TOTAL_FOLDERS=$((counter-1))

cat > "$CLEANUP_SCRIPT" << EOF
#!/bin/bash

echo "Removing all ${TARGET_DIR_NAME} calibration directories..."

# Remove all calibration directories
for i in {1..$TOTAL_FOLDERS}; do
    if [ -d "${TARGET_DIR_NAME}_pre_calibration_\$i" ]; then
        rm -rf "${TARGET_DIR_NAME}_pre_calibration_\$i"
        echo "Removed ${TARGET_DIR_NAME}_pre_calibration_\$i"
    fi
done

echo "Cleanup complete!"
EOF

# Make cleanup script executable
chmod +x "$CLEANUP_SCRIPT"

echo "Successfully created $TOTAL_FOLDERS calibration directories"
echo "Created cleanup script: $CLEANUP_SCRIPT"

