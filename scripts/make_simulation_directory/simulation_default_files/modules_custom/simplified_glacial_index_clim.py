#!/usr/bin/env python3

# Copyright (C) 2021-2023 Guillaume Jouvet <guillaume.jouvet@unil.ch>
# Published under the GNU GPL (Version 3), check at the LICENSE file
# Adapted for paleo climate simulations by Sjur Barndon

import numpy as np
import os
import csv
import tensorflow as tf
import time
import logging
from netCDF4 import Dataset
from scipy.interpolate import interp1d
import scipy.ndimage
import numpy as np
import matplotlib.pyplot as plt

last_printed_century = None

def params(parser):
    # CLIMATE PARAMETERS
    parser.add_argument(
        "--paleo_clim_update_freq", 
        type=float,
        default=1,
        help="Update the climate each X years",
    )
    parser.add_argument(
        "--obs_atmosphere_file",
        type=str,
        default="present_day_observation_atmosphere.nc",
        help="Name of the atmosphere input file for present day CHELSA temperature and precipitation data",
    )
    parser.add_argument(
        "--anomaly_atmosphere_file",
        type=str,
        default="modeled_anomaly_clipped.nc",
        help="Name of the atmosphere input file for the modeled anomaly climate. Calculated from ESM1-2 by subtracting Historical from LGM.",
    )
    parser.add_argument(
        "--delta_temperature_file",
        type=str,
        default="dT_epica.nc",
        help="Name of (1) EPICA or (2) Latitudinally weighted Core Composites input file. Both are delta temperature time series for the climate outside the given time frame (delta_temp), unit: years",
    )
    parser.add_argument(
        "--year_0",
        default=1950,
        type=int,
        help="Year 0 of the climate data",
    )
    parser.add_argument(
        "--LGM_precip_adjustment", 
        help="The adjusment factor for LGM preciptiation, defaults to 0.5", 
        type=float, 
        default=0.5,
    )
    parser.add_argument(
        "--polar_amplification_adjustment",
        help="Ajustment factor for the polar amplification. Defaults to 0.5 as is the global mean around the equator.",
        type=float,
        default=0.5,
    )
    parser.add_argument(
        "--precipitation_scaling",
        type=float,
        default=1.0,
        help="Development scaling factor for precipitation (e.g., 0.5 for 50% reduction, 1.5 for 50% increase)",
    )
    parser.add_argument(
        "--temperature_scaling",
    type=float,
        default=1.0,
        help="Development parameter:  scaling factor for temperature (e.g., 0.5 for 50% reduction, 1.5 for 50% increase)",
    )    
    parser.add_argument(
        "--temperature_addition",
        type=float,
        default=0.0,
        help="Development parameter: temperature additon (e.g., 5 for 5 degrees warming)",
    )
def plot_an_array(array, name):
   plt.figure()
   plt.plot(array)
   plt.savefig(name+".png")
   plt.close()


def initialize(params, state):
    # Load climate data from netcdf file present_day_observation_atmosphere.nc
    observed_atmosphere = Dataset( os.path.join("./data/", params.obs_atmosphere_file))
    observed_elevation = np.squeeze(observed_atmosphere.variables["elevation"]).astype("float32")  # CHELSA Elevation that includes present day ice elevation.
    observed_precipitation = np.squeeze(observed_atmosphere.variables["precipitation"]).astype("float32")  # unit : kg * m^(-2) * month^(-1). This is monthly amounts. 
    observed_temperature= np.squeeze(observed_atmosphere.variables["air_temp"]).astype("float32")  # unit : degree Celsius. This is monthly data (mean daily air temp for the month).
    observed_atmosphere_time = np.squeeze(observed_atmosphere.variables["time"]).astype("float32") # unit: years, TODO:  this is a test
    observed_atmosphere.close()

    # Add chelsa elvation to state
    state.observed_elevation = observed_elevation

    # Add the temperature data to the state
    state.temp_obs = (observed_temperature + params.temperature_addition) * params.temperature_scaling # Optional scaling/addition for testing

    # Add the precipitation data to the state
    state.prec_obs = observed_precipitation * params.precipitation_scaling # Optional scaling for testing

    # Load the paleo climate temperature series
    # Either (1) EPICA signal from the dT_epica.nc file, or (2) the Latitudinally weighted core composites.
    delta_temperature_signal = Dataset(os.path.join("./data/", params.delta_temperature_file))

    # Access the variable data as numpy arrays
    delta_T_raw = np.squeeze(delta_temperature_signal.variables['delta_T'][:])

    # Adjust for polar amplification:
    delta_T_data = delta_T_raw * params.polar_amplification_adjustment 

    time_data = np.squeeze(delta_temperature_signal.variables['time'][:])

    # Get the LGM_precip_adjustment:
    state.pr_adj_LGM = params.LGM_precip_adjustment

    # Find minimum temperature, corresponding to the 0 value in the glacial index
    minimum_temperature = np.nanmin(delta_T_data)
    minimum_temperature_index = np.nanargmin(delta_T_data)
    minimum_temperature_year = 1950 + time_data[minimum_temperature_index]

    #DEBUG OUTPUTS
    print("\nDEBUGGING")
    print(f"minimum_temperature: {minimum_temperature}")
    print(f"minimum_temperature_year: {minimum_temperature_year}")

    # Find the closest index and value for the present(1950)/historical, corresponding to the 1 value in the glacial index
    # TODO: This should perhaps be 1850, i.e preindustrial. Or even the year 2000? Not sure the effect htis would have
    closest_1950_index = np.argmin(np.abs(time_data - 0))
    temperature_1950 = delta_T_data[closest_1950_index]

    print(f"closest_1950_index: {closest_1950_index} (this is an index not a year)")
    print(f"temperature_1950: {temperature_1950}")

    # Create normalized glacial index
    glacial_index = (delta_T_data - minimum_temperature) / (temperature_1950 - minimum_temperature)

    print(f"glacial_index: {glacial_index}")

    # Convert time from "years before present (1950) / BP" to "calander years"
    calendar_years = time_data - params.year_0


    # plot_an_array(glacial_index, "glacial_index_test")
    # plot_an_array(delta_T_raw, "delta_raw_test")
    # plot_an_array(delta_T_data, "delta_data_test")

    print("DEBUG OVER\n")

    # Function to interpolate and set delta_T during update/simulation
    # simulation_time is state.t, left and right values will be used beyond the time series data.
    state.glacial_index_at_runtime = lambda simulation_time: np.interp(simulation_time, calendar_years, glacial_index, left=glacial_index[0], right=glacial_index[-1] ) 
    state.dT_at_runtime = lambda simulation_time: np.interp(simulation_time, calendar_years, delta_T_data, left=delta_T_data[0], right=delta_T_data[-1] )
    state.original_epica_dT_at_runtime = lambda simulation_time: np.interp(simulation_time, calendar_years, delta_T_raw, left=delta_T_raw[0], right=delta_T_raw[-1] )

    delta_temperature_signal.close()
   
    # intitalize air_temp and precipitation fields. The final precipitation and temperature must have shape (12,ny,nx)
    number_months = 12
    state.air_temp = tf.Variable(
        tf.zeros((number_months, state.y.shape[0], state.x.shape[0])),
        dtype="float32", trainable=False
    )
    state.precipitation = tf.Variable(
        tf.zeros((number_months, state.y.shape[0], state.x.shape[0])),
        dtype="float32", trainable=False
    )

    state.tlast_clim_oggm = tf.Variable(-(10**10), dtype="float32", trainable=False)
    state.tcomp_clim_oggm = []



def update(params, state):
    global last_printed_century
    if (state.t - state.tlast_clim_oggm) >= params.paleo_clim_update_freq:
        if hasattr(state, "logger"):
            state.logger.info("update climate at time : " + str(state.t.numpy()))

        try: 
            glacial_index_at_runtime = state.glacial_index_at_runtime(state.t.numpy())
            delta_temperature_at_runtime = state.dT_at_runtime(state.t.numpy())
            original_epica_delta_temperature_at_runtime = state.original_epica_dT_at_runtime(state.t.numpy())
            current_time = state.t.numpy()
        except ValueError:
            logger.error("No more delta temperature data at this time value.")
            return
        
        state.tcomp_clim_oggm.append(time.time())

        # Compute the precipitation variable with the glacial index method: temperature = observed * (G + adjustment * (1-G)) 
        state.precipitation = tf.convert_to_tensor(state.prec_obs * (glacial_index_at_runtime + state.pr_adj_LGM *(1-glacial_index_at_runtime)), dtype="float32")

        # Set the temperature variable 
        state.air_temp = tf.convert_to_tensor(state.temp_obs + delta_temperature_at_runtime, dtype="float32")

        # vertical correction (lapse rates):
        temp_corr_addi = params.temp_default_gradient * (state.usurf - state.observed_elevation)
        temp_corr_addi = tf.expand_dims(temp_corr_addi, axis=0)
        temp_corr_addi = tf.tile(temp_corr_addi, (12, 1, 1))

        # the final precipitation and temperature must have shape (12,ny,nx)
        state.air_temp = state.air_temp + temp_corr_addi

        state.meanprec = tf.math.reduce_mean(state.precipitation, axis=0)  # mean of the 12 month amount values (still spatial)
        state.meantemp = tf.math.reduce_mean(state.air_temp, axis=0)       # mean of the 12 month mean values (still spatial)  
        
        # Add domain average temperature for debugging
        current_century = int(current_time //100) * 100
        if current_century != last_printed_century:
            last_printed_century = current_century
            # represents the mean annual temperature at each location - the average of all 12 monthly temperature values over the full year at each grid cell.
            domain_avg_temp = tf.math.reduce_mean(state.meantemp).numpy()             

            # single value representing the domain-wide average of annual mean monthly precipitation
            domain_avg_prec = tf.math.reduce_mean(state.meanprec).numpy() 
            if hasattr(state, "logger"):
                state.logger.info(f"Time: {current_century:.1f}, delta_temp_at_runtime: {delta_temperature_at_runtime:.3f}°C, glacial_index: {glacial_index_at_runtime:.3f}, domain_avg_temp: {domain_avg_temp:.2f}°C, domain_avg_prec: {domain_avg_prec:.2f} kg m month")
            print(f"Time: {current_time:.1f}, delta_temp_at_runtime: {delta_temperature_at_runtime:.3f}°C, glacial_index: {glacial_index_at_runtime:.3f}, domain_avg_temp: {domain_avg_temp:.2f}°C, domain_avg_prec: {domain_avg_prec:.2f} kg m month", flush=True)
            save_climate_data('climate_output.csv', current_century, original_epica_delta_temperature_at_runtime, delta_temperature_at_runtime, glacial_index_at_runtime, domain_avg_temp, domain_avg_prec)

            # Debug prints
            # print(f"meanprec shape: {state.meanprec.shape}, dtype: {state.meanprec.dtype}")
            # print(f"meantemp shape: {state.meantemp.shape}, dtype: {state.meantemp.dtype}")
            # print(f"precipitation shape: {state.precipitation.shape}")
            # print(f"air_temp shape: {state.air_temp.shape}")
            # print(f"DEBUG: meanprec min/max:{tf.reduce_min(state.meanprec).numpy():.3f}/{tf.reduce_max(state.meanprec).numpy():.3f}")
            # print(f"DEBUG: meantemp min/max:{tf.reduce_min(state.meantemp).numpy():.3f}/{tf.reduce_max(state.meantemp).numpy():.3f}")

        state.tlast_clim_oggm.assign(state.t)

        state.tcomp_clim_oggm[-1] -= time.time()
        state.tcomp_clim_oggm[-1] *= -1


def finalize(params, state):
    pass


def save_climate_data(filepath, current_time, orig_dt, delta_temp, glacial_index, avg_temp, avg_prec):
    """Append climate data to CSV file."""
    file_exists = os.path.isfile(filepath)
    
    with open(filepath, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(['Time', 'original_dt', 'Delta_Temp_C', 'Glacial_Index', 'Domain_Avg_Temp_C', 'Domain_Avg_Prec_kg_m_month'])
            print(f"Created climate csv file at {filepath}")
        else 
            print(f"File {filepath} already exists. Appending new lines (#TODO: remove old data first)")
        writer.writerow([current_time, orig_dt, delta_temp, glacial_index, avg_temp, avg_prec])
