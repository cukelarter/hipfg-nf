#!/usr/bin/env python3
import logging
import sys

logger = logging.getLogger(__name__)

# TODO: replace with read from parameter toml files?
def get_from_init(init_file, var_name):
    """Get from the hipFG.ini some variable. Trim out comments"""
    all_matches=[]
    with open(init_file, "r") as f:
        line = f.readline()
        
        while line:
            if "#" in line:
                line = line.replace(r"\#", "COMMENTPLACEHOLDER") ## if user has back slash preceding pound, its allowed in field name
                if "#" in line:
                    line = line[:line.index("#")]
                line = line.replace("COMMENTPLACEHOLDER", r"\#")

            if line.split("=")[0].rstrip() == var_name:
                all_matches.append(line.split("=")[1].strip())
            
            line = f.readline()
    
    try:
        return all_matches[-1].replace("\"", "")
    except IndexError:
        logger.error(f"Could not find value {var_name} in Init Config file: {init_file}")
        sys.exit(1)
