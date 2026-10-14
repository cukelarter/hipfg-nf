#!/usr/bin/env python3
"""
Generate scripts, which reads from line-by-line input from the mdt
"""
import logging
import os
import sys

import toml

# import select_scripts
from _select_scripts.select_scripts import main as select_scripts
from hipfg_app.write_awk import main as write_awk  # split designation

# import write_awk      # "all in one file" designation
from prep.check_config_descriptors import *
from prep.check_gwas_fields_in_mdt import *
from prep.check_in_table_contents import *
from prep.check_init_config import *
from prep.check_types import *
from prep.determine_bed_format import *
from prep.filer_steps import *
from prep.get_bed_cols import *
from prep.get_config_dicts import *
from prep.get_dirs_from_input_dict import *
from prep.get_id_starting_num import *
from prep.get_mdt_row_dict import *
from prep.set_config_defaults import *

logger = logging.getLogger(__name__)  

def generate_scripts(
    mdt: str,
    config_data,
    date_key: str,
    sample_line: int,
    for_filer: bool,
    skip_mdt_checks: bool,
    simple_mdt: bool,
    verbose: bool,
    verbose_auto_scripts: bool,
    force_overwrite: bool,
    use_same_temp_subdir: bool
):
    # TODO: check that logger is always setup before this
    logger.info("hi from generate_scripts!")

    # TODO: read mdt, get unique from Output Dir row, more efficient than recursion
    ## skipping for now, want to see what breaks first
    # temp_input_dict = get_dirs_from_input_dict(mdt, sample_line)
    
    # TODO: I think the diverging logs start here and should be reworked
    ## it will throw an error later if I am wrong
    # for new_dir in (temp_input_dict["output_directory"], temp_input_dict["temp_directory"], os.path.join(temp_input_dict["temp_directory"], "run_logs")):
    #     os.makedirs(new_dir, exist_ok=True)

    # TODO: This function is more of a validator for input cols than anything? 
    ## does this need to be its own script, or can we compartmentalize similar to above?
    mdt_row_dict, mdt_errors = get_mdt_row_dict(mdt, sample_line, simple_mdt, for_filer)

    ## pull version from TOML instead
    # version=toml.load("./pyproject.toml")['project']['version']
    version="placeholder_v1"
    logger.info(f"Running hipFG v{version}")
    logger.info(f"hipFG run-date={date_key}") # we do this before this step also, maybe unnecessary
    logger.info(f"Running for FileID={mdt_row_dict['fileid']}")
    mdt_row_dict["date_key"] = date_key

    in_table_errors = [] if simple_mdt else check_in_table_contents(mdt_row_dict)
    
    ## get all the fields specified in the config
    ## TODO: If all files in mdt are assumed to be same config, can we add or remove anything?
    # quick hack to get config relative position is using the mdt location 
    ## TODO: Add check if enforcing this, otherwise find another way
    # config_filepath=f"{os.path.dirname(mdt)}/{mdt_row_dict['file_config']}"
    config_filepath=mdt_row_dict["file_config"]
    config_dict = get_config_dicts(config_filepath)
    # TODO: downstream, these should continue to assume boolean
    config_dict["verbose_mode"] = verbose
    config_dict["verbose_auto_scripts"] = verbose_auto_scripts
    config_dict["force_overwrite"] = force_overwrite
    config_dict["use_same_temp_subdir"] = use_same_temp_subdir
    config_dict["for_filer"] = for_filer
    config_dict["simple_mdt"] = simple_mdt

    ## check the init config to make sure that all required fields have been specified
    # TODO: is this necessary? let's skip it for now!
    # check_init_config(input_dict["init_config"], config_dict, input_dict)
    
    ## FILER has extra required fields, especially for metadata
    if for_filer: filer_steps(mdt, mdt_row_dict)
    
    ## make all paths absolute
    ## add mdt pathing to correct #TODO: check this more thoroughly to prevent accidental relative pathing
    # TODO: how  does this related to config dict setup on line 74?
    # for relative_path in ["file_config", "init_config", "temp_directory", "output_directory", "input_file"]:
    for relative_path in ["file_config", "input_file"]:
        mdt_row_dict[relative_path] = os.path.abspath(mdt_row_dict[relative_path])

    if "BED_FORMAT" in config_dict:
        config_dict["bed name"] = config_dict["BED_FORMAT"]
        config_dict["bed required"], config_dict["bed schema"], config_dict["bed required-descriptors"], config_dict["bed optional-descriptors"] = get_bed_cols(config_dict["bed name"], config_data)
        config_dict["bed optional"] = ""
        logger.info(f"Specific format provided! Will execute hipFG for: {config_dict['BED_FORMAT']}")
        check_types(mdt_row_dict, config_dict)
        
    else:
        config_dict["bed name"], config_dict["bed schema"], config_dict["bed required"], config_dict["bed optional"], config_dict["bed required-descriptors"], config_dict["bed optional-descriptors"] = determine_bed_format(config_dict, config_data)
    
    config_dict = set_config_defaults(config_dict)
    check_config_descriptors(config_dict)

    ## check for gwas compatibility
    if (config_dict["bed name"] == "bed3+11 gwas") and (not simple_mdt):
        check_gwas_fields_in_mdt(mdt_row_dict)
    else:
        if not skip_mdt_checks:
            error_count=0
            error_list=[]
            for my_err in mdt_errors+in_table_errors :
                if "warning" in my_err.lower():
                    logger.warning(my_err)
                else:
                    error_list.append(my_err)
                    error_count+=1

            if error_count > 0:
                for my_err in error_list:
                    logger.error(my_err)

                sys.exit(1)
        else:
            logger.warning("MDT checks are being skipped! See below:")
            for mdt_err in mdt_errors:
                logger.error(mdt_err)
                
    logger.info(f"Config Dict: {config_dict}")
    logger.info(f"Input Dict: {mdt_row_dict}")
    logger.info("Starting write_awk...")
    new_config_dict, scripts_required, awk_dict, header_idx_dict, header_idx_dict_full = write_awk(config_dict, mdt_row_dict, "\t", simple_mdt)
    logger.info("Succesfully completed write_awk!")

    if not simple_mdt:
        mdt_row_dict["id_num"] = get_id_starting_num(mdt, sample_line, date_key)
    logger.info("Starting select_scripts...")
    select_scripts(mdt_row_dict, new_config_dict, awk_dict, header_idx_dict, header_idx_dict_full, scripts_required, for_filer, simple_mdt)
    logger.info("Successfully completed select_scripts!")

if __name__=="__main__":
    generate_scripts()