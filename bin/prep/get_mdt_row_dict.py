#!/usr/bin/env python3
# Notes 9/22/26
# Validator script for necessary fields/colnames
# TODO: externalizing, removing "sample line num" requirement

import logging
import sys
import pandas as pd

logger = logging.getLogger(__name__)

def get_mdt_row_dict(
    mdt:str, 
    sample_line_num:int, 
    is_simple_mdt:bool, 
    for_filer:bool
):
    """Build an internal dictionary for the one line of the MDT being evaluated."""
    all_fileids, all_initconfigs = [], []
    # TODO: rework errors to be assessed not line-by-line
    # 1:1 conversion in error logging in itial header check
    # TODO: pandas conversion can solve a few headaches here, including header checks
    # mdt_df = pd.read_csv(mdt,delimiter="\t")
    ## OLD
    with open(mdt, "r") as f:
        line = f.readline()
        line_counter = 1
        while line:
            logger.info(f"Reading line {line_counter}:{line}".strip())
            if line_counter==1:
                input_header=line.rstrip().split("\t")
                try:
                    fileid_idx = next( i for i in range(len(input_header)) if input_header[i].lower()=="fileid" )
                except IndexError:
                    logger.error("Must supply FileID, a unique identifer for each sample.")
                    sys.exit(1)
                    
                try:
                    initconfig_idx = next( i for i in range(len(input_header)) if input_header[i].lower()=="init config" )
                except IndexError:
                    logger.error("Must supply FileID, a unique identifer for each sample.")
                    sys.exit(1)
            else:
                try:
                    all_fileids.append(line.rstrip().split("\t")[fileid_idx])
                    all_initconfigs.append(line.rstrip().split("\t")[initconfig_idx])
                except IndexError:
                    logger.error(f"Could not find column {initconfig_idx} in row {line_counter}! Check your MDT for any extra white-space.")
                    sys.exit(1)
                
            if line_counter == sample_line_num:
                input_line = line.rstrip().split("\t")
                logger.info(f"Retrieving input line {sample_line_num}: {input_line}")
            
            line = f.readline()
            line_counter += 1
    
    ## check for uniqueness of sample-ids
    if len(all_fileids) != len(set(all_fileids)):
        logger.error("FileID detected to belong to multiple samples! All fileIDs must be unique.")
        sys.exit(1)
        
    ## make sure there is only one config init
    ## TODO: If init configs must be consistent then why have it included as part of metadata?
    if len(set(all_initconfigs)) != 1:
        logger.error("Only one Init Config allowed, please make sure that this column contains only one unique value.")
        sys.exit(1)

    if len(input_line) != len(input_header):
        logger.warning(f"Sample #{sample_line_num-1} has {len(input_line)} columns, but the header expects {len(input_header)}. You have empty columns!")
    
    mdt_row_dict = { val.lower().replace(" ","_"):input_line[i] for i, val in enumerate(input_header) if i<len(input_line) }

    ## Everything below this seems solid?

    for to_sanitize in ("fileid", "temp_directory", "output_directory", "input_file"):
        if (" " in mdt_row_dict[to_sanitize]) and not (r"\ " in mdt_row_dict[to_sanitize]):
            mdt_row_dict[to_sanitize]=mdt_row_dict[to_sanitize].replace(" ",r"\ ")

    if not is_simple_mdt:
        try:
            mdt_row_dict["data_source"] = mdt_row_dict["data_source"].replace(" ", "_")
        except KeyError:
            logger.error("Please define Data Source or operate in simple-mdt mode.")
            sys.exit(1)
            
        req_fields = ["fileid", "cell_type", "biosample_type", "input_file", 
            "output_directory", "temp_directory", "file_config", "init_config", "genome_build", 
            "data_source", "id_prefix", "assay", "output_type", 
            "download_date", "release_date", "doi", "pubmed_id",
            "project_url", "original_cell_type_name", "life_stage"]
            
        try:
            mdt_row_dict["assay"] = mdt_row_dict["assay"].replace(" ", "_")
        except KeyError:
            mdt_row_dict["assay"] = "GWAS"
            
        ## to-do: include fileID and output files in this sanitization
        for to_sanitize in ("assay",):
            for restricted_character in ("[", "]", "(", ")"):
                mdt_row_dict[to_sanitize] = mdt_row_dict[to_sanitize].replace(restricted_character, "")
            
        if for_filer:
            req_fields.append("acknowledgements")
            
    else:
        req_fields = ["fileid", "input_file", "output_directory", "temp_directory",
            "file_config", "init_config"]
    
    mdt_errors = []
    for req in req_fields:
        if req not in mdt_row_dict:
            mdt_errors.append(f"Must specify {req} in MDT.")

    if not (mdt_row_dict["genome_build"] in ("hg19", "hg38")):
        mdt_errors.append(f"genome_build must be one of hg19 or hg38. (VALUE: {req})")
    
    return mdt_row_dict, mdt_errors
