#!/usr/bin/env python3
# replacement for hipfg.sh -> hipfg.py startup
# read from toml config file, rather than from run parameters
# (but inline params should still work)

import argparse
import datetime
import os
import sys
from pathlib import Path

import pandas as pd  # heavy-handed, try to restrict?
import toml

from hipfg_app.generate_scripts import generate_scripts
from logger import setup_logger
# import logging

def str_to_bool(v:str) -> bool:
    # explicit splitting, mirror value if not boolean declaration
    if type(v)==bool: return v
    elif v.lower() in ("true","t"): return True
    elif v.lower() in ("false","f"): return False
    else: return v

def main():
    # TODO: move parser to separate function?
    # parse input args, set defaults
    # TODO: standardize inputs (boolean preferred)
    parser = argparse.ArgumentParser()
    parser.add_argument("--mdt")
    parser.add_argument("--log_dir", type=str,default="./logs")
    parser.add_argument("--nextflow", type=str,default=False)
    parser.add_argument("--run_parallel", type=str, default=False)
    parser.add_argument("--num_jobs", type=int, default=0)
    parser.add_argument("--testing", type=str, default=False)
    parser.add_argument("--run_now", type=str, default=False)
    parser.add_argument("--for_filer", type=str, default=False)
    parser.add_argument("--metadata_only", type=str,  default=False)
    parser.add_argument("--replace_metadata", type=str,  default=False)
    parser.add_argument("--simple_mdt", type=str,  default=True)
    parser.add_argument("--skip_mdt_checks", type=str,  default=False)
    parser.add_argument("--force_overwrite", type=str,  default=False)
    parser.add_argument("--verbose", type=str,  default=False)
    parser.add_argument("--verbose_auto_scripts", type=str,  default=False)
    parser.add_argument("--use_same_temp_subdir", type=str,  default=False)
    args = parser.parse_args()
    # TODO: Redo boolean where applicable, find a better way, with typing!
    simple_mdt=str_to_bool(args.simple_mdt)
    skip_mdt_checks=str_to_bool(args.skip_mdt_checks)
    force_overwrite=str_to_bool(args.force_overwrite)
    verbose=str_to_bool(args.verbose)
    verbose_auto_scripts=str_to_bool(args.verbose_auto_scripts)
    use_same_temp_subdir=str_to_bool(args.use_same_temp_subdir)
    for_filer=str_to_bool(args.for_filer)
    # TODO: slated for removal
    _testing=str_to_bool(args.testing)
    _run_now=str_to_bool(args.run_now)
    _metadata_only=str_to_bool(args.metadata_only)
    _replace_metadata=str_to_bool(args.replace_metadata)
    # load toml and time info
    # config_data=toml.load("./run-params.toml")
    config_data=toml.load(args.params_toml)
    # similarly, some formatting also
    for_filer=config_data['params']['for_filer'] # naturally parses TODO: toml natural bool parsing?

    # get current datetime
    formatted_date=datetime.datetime.now().strftime('%Y-%m-%d')
    # TODO: logging system implementation
    # create log directory if it does not exist, add stdout
    os.makedirs(args.log_dir, exist_ok=True)
    # add log
    logger=setup_logger(output_path=f"{args.log_dir}/log")
    if not Path(args.mdt).is_file():
        logger.error("ERROR: MDT cannot be found. If there are spaces, please add quotes around your filepath.")
        sys.exit()
    # hipfg_version=toml.load("./pyproject.toml")['project']['version']
    hipfg_version="placeholder_v1"
    logger.info(f"Running hipFG v{hipfg_version} script generation")
    # check for num jobs if run parallel is true
    if args.num_jobs<1 and args.run_parallel=="true":
        logger.error("ERROR: To run samples in parallel, please specify the number of jobs you want to use")
        sys.exit()
    
    # enumerate over mdt lines to generate scripts
    # TODO: Do we need to iterate?
    logger.info("Starting Script generation")
    mdt_df=pd.read_csv(args.mdt,delimiter="\t")
    # +1 below because len does not capture header, and 
    # generate_scripts does not actually want to read the header as part of stream!
    # and yet, this range/enumerator behavior is still kind of weird!
    for index in range(2,len(mdt_df)+2): 
        logger.info(f"generating script for row {index}")
        generate_scripts(mdt=args.mdt,
            config_data=config_data,
            date_key=formatted_date,
            sample_line=index,
            for_filer=for_filer,
            skip_mdt_checks=skip_mdt_checks,
            simple_mdt=simple_mdt,
            verbose=verbose,
            verbose_auto_scripts=verbose_auto_scripts,
            force_overwrite=force_overwrite,
            use_same_temp_subdir=use_same_temp_subdir
        )
    logger.info("Script Generation Successful!")


if __name__=="__main__":
    main()