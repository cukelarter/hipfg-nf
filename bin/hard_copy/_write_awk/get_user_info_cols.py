#!/usr/bin/env python3
def get_user_info_cols(header_list, header_idx_dict, config_dict):
    """
    For columns not mapped to any pre-defined or expected columns, synthesize them into a new column called user_info.
    This new column is semicolon-delimited.
    """
    # make sure only the columns not used in the core bed columns are included in the user_info section.
    bed_cols = config_dict["bed schema"].split(";")    
    extra_cols = config_dict["bed optional"].split(";")
    header_idx_dict = { k:header_idx_dict[k] for k in header_idx_dict if (k in bed_cols+extra_cols) }
    used_columns = list(header_idx_dict.values())
    if config_dict["PVALUE_STRATEGY"]=="raise10":
        used_columns.remove(header_idx_dict["pval"])
    
    ## create an awk line defining variables not used in determined bed-format columns. Replace some possible variable name characters.
    # run a special version for chromatin interactions format, allowing users to specify new cols.
    allowed_cols = [ config_dict[i] for i in config_dict if "custom_col" in i ]
    
    # print((config_dict["bed name"] == "bed4+19 interact") and not ("ALL_COLUMNS" in allowed_cols))
    if ((config_dict["bed name"] == "bed3+11 gwas") or (config_dict["bed name"] == "bed4+19 interact")) and not ("ALL_COLUMNS" in allowed_cols):
        user_info_str = "(\"" + " \";".join([ f"{val}=\" ${idx+1}" for idx, val in enumerate(header_list) if (val in allowed_cols) ]) + ");"
    else:
        user_info_str = "(\"" + " \";".join([ f"{val}=\" ${idx+1}" for idx, val in enumerate(header_list) if ((idx+1) not in used_columns) ]) + ");"
    
    not_used = [ idx for idx,val in enumerate(header_list) if ((idx+1) not in used_columns) ]
    if (len(not_used)==0) or (user_info_str == "(\");"):
        user_info_str="\"\";"

    return user_info_str
