#!/usr/bin/env python3
#/ Check types
import gzip
import logging
import re
import sys

logger = logging.getLogger(__name__)


def check_types(input_dict:dict, config_dict:dict):
    """If the bed format is specified by name, make sure columns are in the right order."""
    try:
        with gzip.open(input_dict["input_file"], "rt") as f:
            first_line = f.readline()
            header_list = first_line.strip().split(config_dict["sep"])
            second_line = f.readline()
            example_list = second_line.strip().split(config_dict["sep"])
    
    except gzip.BadGzipFile:
        with open(input_dict["input_file"], "r") as f:
            first_line = f.readline()
            header_list = first_line.strip().split(config_dict["sep"])
            second_line = f.readline()
            example_list = second_line.strip().split(config_dict["sep"])

    if config_dict["HAS_HEADER"]:
        joined_header=";".join(header_list)
        if joined_header != config_dict["bed schema"]:
            logger.error("Header name differs from expected! Manually label columns in your config.")
            logger.error("Provided: {}, expected: {}".format(joined_header, config_dict["bed schema"]))
            sys.exit(1)
        content_list = example_list
    else:
        content_list = header_list
        
    type_regex={"chr":"[0-9]+",
    "chrStart":"[0-9]+",
    "chrEnd":"[0-9]+",
    "itemRgb":"[0-9]+,[0-9]+,[0-9]+",
    "chr(hg38)":"[0-9]+","chrStart(hg38)":"[0-9]+","chrEnd(hg38)":"[0-9]+",
    "chr(hg19)":"[0-9]+","chrStart(hg19)":"[0-9]+","chrEnd(hg19)":"[0-9]+",
    "strand":"[.+\\-]"}
    
    logger.info("Checking for compatible data types.")
    bed_cols = config_dict["bed schema"].split(";")
    for idx, col_name in enumerate(bed_cols):
        if col_name not in type_regex:
            continue
        try:
            _try_match = re.search(type_regex[col_name], content_list[idx]).group()
        except AttributeError:
            logger.error(f"BED_FORMAT specified, but field value {content_list[idx]} in {col_name} does not match regex \"{type_regex[col_name]}\".")
            sys.exit(1)
  