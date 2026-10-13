#!/usr/bin/env python3
# Get config dicts
import logging
import sys

logger = logging.getLogger(__name__)

def str_to_bool(v:str) -> bool:
    # explicit splitting, mirror value if not boolean declaration
    if type(v)==bool: return v
    elif v.lower() in ("true","t"): return True
    elif v.lower() in ("false","f"): return False
    else: return v

def get_config_dicts(my_config:str):
    """
    Save into a dictionary EVERY line from the config where there is an equals (=) sign. 
    Also, save to the dictionary the default separator "\t".
    """
    config_args_dict = {}
    with open(my_config, "r") as f:
        line = f.readline()
        _taking_args=False
        while line:
            line = line.replace(r"\#", "POUNDSYMBOL")
            line = line.split("#")[0]
            line = line.replace("POUNDSYMBOL","#")
            if "=" in line:
                try:
                    line_left, line_right=line.rstrip().split("=")
                    config_args_dict[line_left] = line_right
                except ValueError:
                    logger.error("Could not unpack. Halting section.")
                    break    
            line = f.readline()

    ## some manual replacements to account for Python eccentricities:
    if "sep" not in config_args_dict:
        config_args_dict["sep"] = "\t"
    if config_args_dict["sep"] == "\\t":
        config_args_dict["sep"] = "\t"
    ## Force boolean conversion for cases where config dict is string-bool
    config_args_dict = {k: str_to_bool(v) for k,v in config_args_dict.items()}
    ## check required fields
    req_fields = ["IS_BASE_ONE", "HAS_HEADER"]
    config_args_dict["SPLIT_CHR"] = config_args_dict.get("SPLIT_CHR", False) # set default value
    for req in req_fields:
        if req not in config_args_dict:
            logger.error(f"Must specify {req} in the config.")
            sys.exit(1)
    if config_args_dict["SPLIT_CHR"]:
        if "JOBS_PER_SAMPLE" not in config_args_dict:
            logger.warning("JOBS_PER_SAMPLE missing and SPLIT_CHR is true! Defaulting to running chromosomes in parallel on 2 jobs.")
            config_args_dict["JOBS_PER_SAMPLE"] = 2
        else:
            config_args_dict["JOBS_PER_SAMPLE"] = int(config_args_dict["JOBS_PER_SAMPLE"])
    

    return config_args_dict
