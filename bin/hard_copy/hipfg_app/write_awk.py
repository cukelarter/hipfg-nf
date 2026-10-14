#!/usr/bin/env python3
"""
Take in a manually curated column mapping file. Generate an appropriate awk 
    command to create a final file with chr;chrStart;chrEnd;name;non_ref_af;strand;ref;alt;gene;gtex_attributes. 

Check for any missing columns, and throw error if necessary. Return a list with flags indication which scripts should be run.
    Scripts may be required and determined via this script even if an awk script is never written or used. 

Also, throw errors if the types seem incorrect.
"""
import logging
import os
import re

from _write_awk.detect_cases import detect_cases
from _write_awk.get_chr import get_chr
from _write_awk.get_config_idx import get_config_idx
from _write_awk.get_header_and_first import get_header_and_first
from _write_awk.get_user_info_cols import get_user_info_cols
from _write_awk.write_awk_via_dict import write_awk_via_dict

logger = logging.getLogger(__name__)  

def main(
    cfg_dict:dict, 
    input_dict:dict, 
    sep:str, 
    is_simple_mdt:bool
    ):
    """Call fns."""
    _out_path = os.path.join(input_dict["temp_directory"], "run_logs", "hipFG_script_log_{}.txt".format(input_dict["fileid"]))
    header_list, example_list = get_header_and_first(input_dict["input_file"], cfg_dict)

    ## get header dict if columns aren't listed explicitly.
    header_idx_dict, header_idx_dict_full = get_config_idx(header_list, cfg_dict)
    # create dict for optional and required columns. Req columns not always in output. 
    keys_use = (cfg_dict["bed schema"]+";"+cfg_dict["bed required"]).split(";")
    if cfg_dict["bed optional"] != "":
        keys_use += cfg_dict["bed optional"].split(";")
    dict_to_use = { i: str(header_idx_dict.get(i,"NR")) for i in keys_use } 
    # logger.info(dict_to_use)
    # logger.info(cfg_dict)
    # TODO: mixed-use of boolean and column designators in config is making things difficult
    # TODO: Unclear why dict_to_use and cfg_dict are separated at this point
    # dict_to_use={k: v for k,v in dict_to_use.items() if v!="NR"} # declared column IDs
    ## drop booleans from cfg for comparison
    cfg_dict_bool={k:v for k,v in cfg_dict.items() if type(v) != bool} 
    dict_to_use.update({ 
            k:v for k,v in cfg_dict.items()
            if type(v)==bool or ((k == k.lower()) or k=="LOOKUP_COL") and (re.search("\".*\"", v)!=None)
        })
    if cfg_dict["bed name"]=="bed4+19 interact":
        interaction_attr_dict={k:str(header_idx_dict[k]) for k in header_idx_dict if "attr_label" in k}
        dict_to_use.update(interaction_attr_dict)

    ## perform check for data types
    chrom_keys = [ cfg_dict[my_key] for my_key in cfg_dict if ((my_key[-5:].lower() == "chrom") & (my_key != "TARGET_CHROM")) ]
    
    if ("BED_FORMAT" in cfg_dict) == False:
        chrom_example = chrom_keys[0]
        if "-split" not in chrom_example:
            cfg_dict["CHR_IS_NUM"] = get_chr(example_list, header_idx_dict, cfg_dict)
        else:
            cfg_dict["CHR_IS_NUM"] = False # don't add a "chr" to the awk script. The position_splitter script will handle whether or not it is missing.  
    else:
        cfg_dict["CHR_IS_NUM"] = False

    if (cfg_dict["bed name"]=="bed3+17 qtl") and (cfg_dict.get("TARGET_CHROM","")!=""):
        if "-split" not in cfg_dict.get("TARGET_CHROM",""):
            cfg_dict["TARGET_CHROM_IS_NUM"] = get_chr(example_list, header_idx_dict, cfg_dict, "TARGET_CHROM")
        else:
            cfg_dict["TARGET_CHROM_IS_NUM"] = False

    if cfg_dict["bed name"]=="bed3+17 qtl" or cfg_dict["bed name"]=="bed3+11 gwas":
        # get all other columns specified by the input, and put into the attr column
        user_info_set_vars_str = get_user_info_cols(header_list, header_idx_dict, cfg_dict)

        if user_info_set_vars_str != "\"\";":
            dict_to_use["user_input"] = user_info_set_vars_str

    ## create awk - this is where handle_cases is called
    logger.info(f"Original dict_to_use: {dict_to_use}")
    dict_to_use, scripts_needed, cfg_dict = detect_cases(dict_to_use, cfg_dict, header_list, input_dict, is_simple_mdt)

    write_awk_via_dict(dict_to_use, cfg_dict, input_dict, header_idx_dict)

    if cfg_dict["bed name"] == "bed3+11 gwas":
        tmp_cfg = dict(cfg_dict)
        tmp_input_dict = dict(input_dict)
        if cfg_dict["CREATE_PVALUE_ONLY_FILE"]:
            tmp_cfg["DO_PVALUE_ONLY"]=True
            tmp_input_dict["fileid"] = tmp_input_dict["fileid"]+"_pvalue_only"
            write_awk_via_dict(dict_to_use, tmp_cfg, tmp_input_dict, header_idx_dict)
            cfg_dict["awk script_pvalue"] = os.path.join(input_dict["temp_directory"], "awk_script_{}.sh".format(input_dict["fileid"]+"pvalue_only"))

    cfg_dict["awk script"] = os.path.join(input_dict["temp_directory"], "awk_script_{}.sh".format(input_dict["fileid"]))
    return cfg_dict, scripts_needed, dict_to_use, header_idx_dict, header_idx_dict_full
