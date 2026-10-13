#!/usr/bin/env python3
import logging
import re
import sys

logger = logging.getLogger(__name__)

def get_config_idx(header_list, cfg_dict):
    # TODO: calling some issues related to cfg dict, bool values can cause errors
    # upstream, in set_config_defaults, we resolve boolean designations
    # TODO: should these boolean values be split from "config" designation? In run-params.toml?
    """
    Using the selected column names and return the column indices.
    Generates a dictionary associating each declared column with the number of its column.
    """
    ## in making sure all necessary columns are assigned to legitimate fields, pass over ones that are expected and not necessarily
    ## associated with input fields. 
    ## Also: allow up to 100 split columns (arbitrary)
    expected_descriptors = ["bed required-descriptors", "bed optional-descriptors", "verbose_mode", "verbose_auto_scripts", "force_overwrite", "use_same_temp_subdir"] + \
        cfg_dict["bed required-descriptors"].split(";") + cfg_dict["bed optional-descriptors"].split(";") + \
        [ "SPLIT_CHARACTERS_"+str(i) for i in range(1,10) ] + [ "FILTER_COL_"+str(i) for i in range(1,10) ]
    
    header_dict={}
    for cfg_key in cfg_dict:
        input_col_name = cfg_dict[cfg_key]
        ## Skip boolean entries (TODO:does this work?)
        if type(input_col_name)==bool: continue
        logger.debug(f"{cfg_key}: {input_col_name}")
        if (input_col_name == "") and not (cfg_key in expected_descriptors):
            logger.info(f"Column {cfg_key} left not assigned in new data.")
            continue
        if cfg_key in ("sep", "bed name", "bed schema", "bed required", "bed optional"):
            continue
        found_idx = [ i for i in range(len(header_list)) if (header_list[i]==input_col_name) ]
        if len(found_idx)!=0:
            header_dict[cfg_key]=found_idx[0]+1
        else:
            ## manually allow for times non-existent columns are acceptable.
            if (len(found_idx)==0) and not (cfg_key in expected_descriptors) and not ("-split" in input_col_name) \
                    and input_col_name != "ALL_COLUMNS" \
                    and re.search('".*"', input_col_name) == None:
                if cfg_key == "TARGET_HAS_SPAN":    
                    logger.error("TARGET_HAS_SPAN is obsolete in v1.4.0+. Please use ADD_SPAN_TO_TARGET instead.")
                    sys.exit(1)
                    
                logger.error(f"Column assigned to non-existent new field: {cfg_key} was assigned to {input_col_name}.")
                sys.exit(1)
            if re.search("\".*\"", input_col_name) != None:
                logger.warning(f"Static column inserted! {cfg_key} assigned to {input_col_name}.")

    if cfg_dict.get("BED_FORMAT") != None:
        my_schema = cfg_dict["bed schema"].split(";")
        header_dict = {val:(idx+1) for idx, val in enumerate(my_schema) }

    header_dict_full={}
    header_dict_full = { header_list[i]:(i+1) for i in range(len(header_list)) }
    
    
    return header_dict, header_dict_full

