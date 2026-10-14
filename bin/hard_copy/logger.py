#!/usr/bin/env python3
import logging
import os
import sys
from datetime import date


def handle_same_file(output_path, curr_date):
    """Get the run log date from the previous file. Attempt to create a new output directory for it, and move it there."""
    
    with open(output_path, "r") as f:
        all_lines = f.readlines()
    date_line = [line for line in all_lines if "hipFG run-date" in line]
    try:
        new_date_key = date_line[0].split("=")[-1].rstrip()
    except IndexError:
        new_date_key = curr_date # if a date wasn't saved before, that means it errored out. Just replace errored-out logs. 

    if new_date_key != curr_date:
        # if dates differ, move old version to a new folder. 
        new_folder = os.path.join(os.path.dirname(output_path), "v"+new_date_key.replace(" ","_").replace(":","-"))

        if not os.path.exists(new_folder):
            os.mkdir(new_folder)
            
        if not os.path.exists(os.path.join(new_folder, os.path.basename(output_path))):
            os.rename(output_path, os.path.join(new_folder, os.path.basename(output_path)))

def setup_logger(
    output_path:str="./logs/log",
    curr_date:str=date.today().strftime("%m_%Y"), 
    verbose_mode:bool=True
    ):
    #TODO can we remove script_name?
    ## Establish the logger to write to stdout + a log file.
    # Create a logger
    my_logger = logging.getLogger()
    
    my_logger.handlers = []

    my_logger.setLevel(logging.DEBUG)

    # Create a file handler to log to a file
    #TODO: finalize this temp change, to wipe log before relaunch
    # if (os.path.exists(output_path)) and (script_name == "hipFG.py"):
    if (os.path.exists(output_path)):
        os.remove(output_path)
        # handle_same_file(output_path, curr_date)

    file_handler = logging.FileHandler(output_path)
    stream_handler = logging.StreamHandler(sys.stdout)

    # Create a stream handler to log to stdout
    file_handler.setLevel(logging.INFO)
    if verbose_mode == "true":
        stream_handler.setLevel(logging.INFO)
    else:
        stream_handler.setLevel(logging.WARNING)


    # Create a formatter to specify the log format
    log_format = "[%(levelname)s]\t%(asctime)s\t%(funcName)s : %(message)s"
    date_format = "%m/%d/%y-%H:%M:%S"

    formatter = logging.Formatter(log_format, datefmt=date_format)

    # Set the formatter for the handlers
    file_handler.setFormatter(formatter)
    stream_handler.setFormatter(formatter)

    # Add the handlers to the logger
    my_logger.addHandler(file_handler)
    my_logger.addHandler(stream_handler)

    return my_logger
