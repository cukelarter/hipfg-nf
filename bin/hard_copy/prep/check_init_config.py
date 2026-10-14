#!/usr/bin/env python3
# Notes 9/22/26
# there is some overlap in the required fields, and some of these are not accurate

import logging
import sys

logger = logging.getLogger(__name__)

def check_init_config(init_file, file_config_dict, input_dict):
    """Make sure that required fields are specified."""
    required_fields=["resources_dir", "dbSNP_hg19", "dbSNP_hg38", "hgnc_gencode_hg38", 
    "hgnc_gencode_hg19", "celltypes_dict", "Giggle", "assays", "output_types",
    "tabix_use", "python_use", "samtools_use", "reference_genome_hg19", "reference_genome_hg38"]

    with open(init_file, "r") as f:
        keep_lines = [line.replace(" ","").strip() for line in f if "=" in line]
        keep_lines = [ line.split("#")[0] for line in keep_lines ]
        keep_lines = [ line for line in keep_lines if len(line)>0 ] # this allows commenting out lines in the config.
        init_dict = { line.split("=")[0]:line.split("=")[1] for line in keep_lines }

    for req in required_fields:
        if req not in init_dict:
            logger.error(f"Required field {req} not present in INIT config. (*ini file).")
            sys.exit(1)

    if file_config_dict.get("SPLIT_CHR",False) and f"dbSNP_dir_{input_dict['genome_build']}" not in init_dict:
        logger.error("dbSNP_dir_{} must be specified to run this pipeline and variant normalization in parallel.".format(input_dict["genome_build"]))
        sys.exit(1)
