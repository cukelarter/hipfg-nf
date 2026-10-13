#!/usr/bin/env python3
import logging
import os
import sys

logger = logging.getLogger(__name__)

def determine_bed_format(config_dict:dict, config_data):
    """
    Using the input config and the bed schemas file, determine which of the predetermined
    bed formats best matches the input in the config.
    """
    logger.info("Determining BED format for unknown schema type.")
    declared_cols=set(config_dict.keys())
    
    # bed_schemas_file=os.path.join(".", "resources", "BED_schemas.tsv")
    bed_schemas_file=os.path.join(config_data['params']['resource_dir'], "BED_schemas.tsv")
    best_overlap, best_format, best_schema = 0, None, None
    with open(bed_schemas_file, "r") as f:
        line = f.readline()
        line = f.readline() # skip the header line
        while line:
            line_name, _, line_schema, line_required, line_optional, line_desc_required, line_desc_optional = line.replace("\n","").split("\t")
            line_name = " ".join(line_name.split(" ")[1:])
            
            expected_cols = set(line_required.split(";"))

            overlap = len(declared_cols & expected_cols)
            if (overlap == len(expected_cols)) and (overlap > best_overlap):
                best_overlap = overlap
                best_format = line_name
                best_schema = line_schema
                best_required = line_required
                best_optional = line_optional
                best_desc_required = line_desc_required
                best_desc_optional = line_desc_optional

            line = f.readline()

    logger.info(f"{best_format} determined as the best format.")
    try:
        return best_format, best_schema, best_required, best_optional, best_desc_required, best_desc_optional
    except UnboundLocalError:
        logger.error("The correct bed schema could not be found! Config does not contain cover enough columns to fulfill required columns of an expected type. Correct config txt file.")
        sys.exit(1)
