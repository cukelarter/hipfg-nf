#!/usr/bin/env python3
import logging

## TODO: what's the difference between this and "get_config_dicts"?

logger = logging.getLogger(__name__)

def str_to_bool(v:str) -> bool:
    # explicit splitting, mirror value if not boolean declaration
    if type(v)==bool: return v
    elif v.lower() in ("true","t"): return True
    elif v.lower() in ("false","f"): return False
    else: return v

def set_config_defaults(config_dict:dict):
    """Define fields that may be missing from the config. 
    Additionally, set such vars to be lowercase and not simply t or f.

    #TODO: have defaults set in some external file
    """
    logger.info("Setting default config fields.")
    acceptable_values={
        "FDR_CUTOFF":"signif_values", # key value for floating point, between 0 and 1
        "NOMINAL_CUTOFF":"signif_values",
        "NOMINAL_CUTOFF_2": ["signif_values", "none"], 
        "PVALUE_STRATEGY":["exact","raise10"],
        "ANCHOR_ANNOT_STRATEGY":["whole","midpoint"]
    }

    def_values = {
        "PVALUE_STRATEGY":"exact",
        "FDR_CUTOFF":"0.05",
        "NOMINAL_CUTOFF":"0.05",
        "NOMINAL_CUTOFF_2":"none",
        "ANCHOR_ANNOT_STRATEGY":"whole",
        "TARGET_CHROM":"NR",
        "TARGET_START":"NR",
        "TARGET_END":"NR",
    }

    false_desc_list = ["CALC_FDR", "CALC_AF", "SEP_BY_SIGNIF", "SEP_BY_NOMINAL", "SEPARATE_VARIANT_TYPES", "SPLIT_CHR", "INDEX_INDELS_SEPARATE", "SEP_CIS_TRANS", "KEEP_ALL_VALID_ASSOCIATIONS", "CREATE_PVALUE_ONLY_FILE", "DO_PVALUE_ONLY", "ADD_SPAN_TO_TARGET", "LOOKUP_TARGET_SPAN"]
    def_values.update({i:False for i in false_desc_list})
    logger.info(f"Default Config Values: {def_values}")

    bool_desc_list=[ i for i in def_values if (def_values[i]==True or def_values[i]==False) ]
    # acceptable_values.update({i:["true", "TRUE", "t", "T", "false", "FALSE", "f", "F"] for i in bool_desc_list})
    acceptable_values.update({i:[True, False] for i in bool_desc_list})

    opt_desc_list=[ i for i in config_dict["bed optional-descriptors"].split(";") if not (i in ["FILTER_COL", "BED_FORMAT", "custom_col"]) ]
    target_table_defs = { i:"NR" for i in opt_desc_list if "TARGET_TABLE" in i }
    def_values.update(target_table_defs)
    
    for opt_desc in opt_desc_list:
        if not (opt_desc in config_dict):
            config_dict[opt_desc]=def_values[opt_desc]
        # these are already boolean; can skip #TODO: make sure this doesn't break something
        # if opt_desc in bool_desc_list:
            # config_dict[opt_desc]=config_dict[opt_desc].lower()
            # if config_dict[opt_desc]==True: config_dict[opt_desc]="true"
            # if config_dict[opt_desc]==False: config_dict[opt_desc]="false"
    
    # again, these should be boolean already, so we can skip
    # fields_to_norm=["HAS_HEADER", "IS_BASE_ONE"]
    # for conf_field in fields_to_norm:
    #     print(f"{conf_field}/{config_dict[conf_field]}")
    #     config_dict[conf_field]=config_dict[conf_field].lower()
    #     if config_dict[conf_field]=="t": config_dict[conf_field]="true"
    #     if config_dict[conf_field]=="f": config_dict[conf_field]="false"

    ##TODO: add check for acceptable values passed to each of these
    # using acceptable_values

    ## Force boolean conversion for cases where config dict is string-bool
    config_dict = {k: str_to_bool(v) for k,v in config_dict.items()}

    return config_dict
