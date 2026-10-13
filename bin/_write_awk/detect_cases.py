#!/usr/bin/env python3
import logging
import handle_cases

logger = logging.getLogger(__name__)

def detect_cases(awk_dict, config_dict, header_list, input_df, is_simple_mdt):
    """
    Based on the bed-format, determine which columns are missing. There are specific cases of columns that may be missing.
    After the first pass of the awk script has been determined (in fn write_awk) take that script and make changes to include:
    * changes to variables (such as adding text to a chromosome name)
    * a calculation of a variable (such as beta from beta.se and z-score)
    * adding a new variable (such as priming for including a new column)
    """
    ## get the maximum number used in the current awk script.
    scripts_req = []
    new_awk_dict = dict(awk_dict)
    ## replace text for specific circumstances.
    for chr_end in ["chrEnd", "chromEnd"]:
        if chr_end in awk_dict and awk_dict[chr_end]=="NR":
            logger.info(f"Adding 1 for {chr_end}, since it is undefined!")
            new_awk_dict[chr_end]="chrStart+1" if chr_end=="chrEnd" else "chromStart+1"
    if awk_dict.get("sourceEnd", "wrong format") =="NR":
        logger.info("Adding 1 for sourceEnd, since it is undefined!")
        new_awk_dict["sourceEnd"]="sourceStart+1"

    if awk_dict.get("targetEnd", "wrong format") =="NR":
        logger.info("Adding 1 for targetEnd, since it is undefined!")
        new_awk_dict["targetEnd"]="targetStart+1"
    
    if config_dict["bed name"] == "bed3+17 qtl":
        scripts_req, new_awk_dict, config_dict = handle_cases.handle_qtls(new_awk_dict, awk_dict, config_dict, header_list, input_df, is_simple_mdt)
    
    if config_dict["bed name"] == "bed3+11 gwas":
        scripts_req, new_awk_dict, config_dict = handle_cases.handle_gwas(new_awk_dict, awk_dict, config_dict, header_list, input_df, is_simple_mdt)
    
    if config_dict["bed name"] == "bed4+19 interact":
        scripts_req, new_awk_dict, config_dict = handle_cases.handle_interactions(new_awk_dict, awk_dict, config_dict, header_list, input_df, is_simple_mdt)
    
    if config_dict["CHR_IS_NUM"]:
        #  add text to chr section in awk
        new_awk_dict["chrom"] = "\"chr\" $" + awk_dict["chrom"]
    
    if config_dict["IS_BASE_ONE"]:
        for chr_start in ("chrStart", "chromStart", "position"):
            if chr_start in new_awk_dict: # determining whether to use chrStart or chromStart.
                if "-split" in config_dict.get(chr_start,""): # if using better_splitter, 0/1-based counting already accounted for
                    continue
                    
                new_awk_dict[chr_start] = new_awk_dict[chr_start]+"-1"

    new_awk_dict.update({i:"\"NR\"" for i,v in new_awk_dict.items() if type(v)==str and v=="NR"})
    logger.info(f"New Awk dict: {new_awk_dict}")
    logger.info(f"Scripts: {scripts_req}")
    logger.info(f"Config Dict: {config_dict}")

    return new_awk_dict, scripts_req, config_dict
  