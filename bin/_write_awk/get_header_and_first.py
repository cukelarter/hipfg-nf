#!/usr/bin/env python3
import gzip
import logging

logger = logging.getLogger(__name__)

def get_header_and_first(input_file, config_dict):
    """Get the header line and the one that follows. Try with gzip, then without if that breaks."""
    
    sep = config_dict["sep"]
    if config_dict["HAS_HEADER"]:
        try:
            with gzip.open(input_file.replace(r"\ ", " "), "rt") as f:
                first_line = f.readline()
                header_list = first_line.strip().split(sep)
                second_line = f.readline()
                example_list = second_line.strip().split(sep)
        except gzip.BadGzipFile:
            with open(input_file, "r") as f:
                first_line = f.readline()
                header_list = first_line.strip().split(sep)
                second_line = f.readline()
                example_list = second_line.strip().split(sep)
    else:
        logger.info("Header missing. Using columns V0, V1, V2...")
        try:
            with gzip.open(input_file, "rt") as f:
                first_line = f.readline()
                example_list = first_line.strip().split(sep)
                header_list = [ "V"+str(i) for i in range(len(example_list)) ]
        except gzip.BadGzipFile:
            with open(input_file, "r") as f:
                first_line = f.readline()
                example_list = first_line.strip().split(sep)
                header_list = [ "V"+str(i) for i in range(len(example_list)) ]  
    
    return header_list, example_list
