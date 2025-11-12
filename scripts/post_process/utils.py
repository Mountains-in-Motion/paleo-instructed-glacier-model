#!/usr/bin/env python3
"""
Common utility functions for post-processing scripts.
"""

def convert_year_to_timestep(year):
    """Converts the year to time step format for the purpose of naming. e.g.:
    - ICE00000.shp (present-day: the year 2000) 
    - ICE00001.shp (100 years ago)
    - ICE00010.shp (1000 years ago)
    - ICE00100.shp (10.000 years ago) 
    - ICE01300.shp (130.000 years ago) 

    This function takes a year in BC format and converts it to the specific name
    conventions listed above. 
    """
    present_year = 2000
    difference_to_present = 0 
    year = int(year)
    if year < 0:
        difference_to_present = abs(year) + present_year
    else:
        difference_to_present = (present_year - year )

    timestep_number = difference_to_present / 10
    return timestep_number

def set_name_with_timestep_format(time_step):
    """Takes the time_step string and creates a unique name with the timestep format: ICE0010"""
    time_step = int(time_step)
    with_leading_zeros = ("{:05d}".format(time_step))
    time_step_format_new_name = "ICE" + with_leading_zeros
    return time_step_format_new_name
