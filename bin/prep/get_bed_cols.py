#!/usr/bin/env python3
import logging
import os
import sys

logger = logging.getLogger(__name__)

def get_bed_cols(bed_name:str):
    """If the bed schema is declared directly, instead of determining it based on column names, return the expected columns.
    These will be used in case any changes are needed.
    """
    bed_schemas_file=os.path.join('.', "resources", "BED_schemas.tsv")
    if "bed " not in bed_name:
        bed_name="bed " + bed_name
        
    with open(bed_schemas_file, "r") as f:
        line = f.readline()
        while line:
            line_name, _, line_schema, line_required, _line_optional, line_desc_required, line_desc_optional = line.replace("\n","").split("\t")
            if line_name == bed_name:
                best_schema = line_schema
                best_required = line_required
                best_desc_required = line_desc_required
                best_desc_optional = line_desc_optional
                
            line = f.readline()
    try:        
        return best_required, best_schema, best_desc_required, best_desc_optional
    except UnboundLocalError:
        logger.error(f"{bed_name} is not a valid pre-defined bed format name!")
        sys.exit(1)
