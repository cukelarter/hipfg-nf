#!/usr/bin/env python3
import logging
import sys

logger = logging.getLogger(__name__)

def check_gwas_fields_in_mdt(input_dict:dict):
    """After the input_df dictionary has already been populated, check it for the required and optional GWAS fields."""
    logger.info("Checking for required GWAS fields in MDT.")
    req_fields_gwas = ["fileid", "input_file", "output_directory", "temp_directory", 
            "file_config", "init_config", "genome_build", "data_source", 
            "id_prefix", "download_date", "release_date", 
            "doi", "project_url"]
    
    gwas_fields = ["PMID", "Year", "Population", "Cases", 
        "Controls", "Sample size", "Markers", "Platform",
        "Consents", "Author", "Related publications", 
        "Phenotypes", "Platform", "Data use limitations"]

    gwas_fields = req_fields_gwas + gwas_fields

    to_define=[]
    for i in gwas_fields:
        if (i.lower().replace(" ", "_") in input_dict) == False:
            to_define.append(i)
    
    if len(to_define)>0:
        logger.error(f"For GWAS runs, please define all of: {', '.join(to_define)}.")
        sys.exit(1)
    