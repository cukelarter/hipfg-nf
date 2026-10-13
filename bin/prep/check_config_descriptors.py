#!/usr/bin/env python3
import logging
import sys

logger = logging.getLogger(__name__)

def check_config_descriptors(config_dict:dict):
    logger.info("Checking for required and optional config descriptors.")
    req_descriptors = config_dict["bed required-descriptors"]
    _opt_descriptors = config_dict["bed optional-descriptors"]
    
    ## req
    req_list = req_descriptors.split(";")
    for req_desc in req_list:
        if not (req_desc in config_dict):
            logger.error(f"For this output format type, please specify {req_desc} in the File Config.")
            sys.exit(1)
