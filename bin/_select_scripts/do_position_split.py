#!/usr/bin/env python3
import logging
import re
import sys

logger = logging.getLogger(__name__)  

def do_position_split(awk_dict, config_dict, header_idx_dict_full, scripts_required):
    """Add the better_splitter function to the auto_pipeline"""
    _user_cols = re.findall('(\"[a-zA-Z0-9_;:-]*=\" \\$[0-9]+)', awk_dict.get("user_input", "")) # get the list of quote-closed column names followed by the "$number" pattern.
    # to do: add option to use fields that are also used in other fields. e.g. pull section from gene even if target=gene.
    defined_fields_to_split = [ i for i in config_dict if "-split" in str(config_dict[i]) ]
    new_def = []
    spl_num_min, spl_num_max = None, None
    for i in defined_fields_to_split:
        field_input = config_dict[i]
        spl_num = int(field_input[(field_input.index("-split")+6):])
        if spl_num_min == None and spl_num_max == None:
            spl_num_min, spl_num_max = spl_num, spl_num
            new_def.append(i)
        if spl_num<=spl_num_min:
            new_def = [i] + new_def
            spl_num_min = spl_num
        else:
            spl_num_max = spl_num
            new_def.append(i)

    new_def = defined_fields_to_split
   

    all_split_args = []
    split_col_count = 0
    _chr_comb, _chrStart_comb = "", ""
    for field in defined_fields_to_split:
        field_input = config_dict[field]
        unsplit_field = field_input[:field_input.index("-split")]
        _col_using_field = [ i for i in config_dict if unsplit_field == config_dict[i]]
        pull_col_idx = header_idx_dict_full[unsplit_field]-1

        split_idx = field_input[(field_input.index("-split")+6):]
        split_idx = int(split_idx)-1
        new_split_arg = [str(pull_col_idx) + "-" + str(split_idx)]
        
        if len(all_split_args)>0:
            first_element_num = all_split_args[0].split("-")[0]
            if pull_col_idx<int(first_element_num):# todo: add a general function to make sure split args are in ther right order always
                all_split_args = new_split_arg + all_split_args
            else:
                all_split_args = all_split_args + new_split_arg
        else:
            all_split_args += new_split_arg
                
        split_col_count += 1
    
    better_splitter_args = ""
    chrom_idx_arg = ""
    chrom_start_arg = ""
    if ("chr_colon_pos_via_position_splitter" in scripts_required) or (config_dict["IS_BASE_ONE"]):
        split_fields_sorted = list(config_dict["splitting_fields"].keys())
        split_fields_sorted.sort # FIXME: Does this do anything?

        if config_dict["bed name"]=="bed3+11 gwas":
            chr_start_field = [ all_split_args[i] for i in range(len(split_fields_sorted)) if "position" in config_dict["splitting_fields"][split_fields_sorted[i]] ]
        else:
            chr_start_field = [ all_split_args[i] for i in range(len(split_fields_sorted)) if "chromStart" in config_dict["splitting_fields"][split_fields_sorted[i]] ]
        
        chr_field = [ all_split_args[i] for i in range(len(split_fields_sorted)) if "chrom" in config_dict["splitting_fields"][split_fields_sorted[i]] ]

        if "chr_colon_pos_via_position_splitter" in scripts_required:
            if len(chr_field)>0:
                chr_use = chr_field[0]
            else:
                chr_use = awk_dict["chrom"].replace("\"chr\" $","").replace("$","")
            
            if len(chr_start_field)>0:
                chr_start_use = chr_start_field[0]
            else:
                chr_start_use = awk_dict.get("chromStart", "NA").replace("-1","")
                if chr_start_use=="NA":
                    try:
                        chr_start_use=awk_dict["position"].replace("-1", "")
                    except KeyError:
                        logger.error("Could not determine starting position for position splitter step. Please specify chromStart or position.")
                        sys.exit(1)

            better_splitter_args += f" --chromosome_idx \"{chr_use}\""
            chrom_idx_arg = f" --chromosome_idx \"{chr_use}\""
            better_splitter_args += f" --chr_start \"{chr_start_use}\""
            chrom_start_arg = f" --chr_start \"{chr_start_use}\""
            _chr_col_finished = True

    rm_split_input=False
    if "chr_start" in better_splitter_args:
        new_text = "\ncall_script $scripts_dir/column_imputing_scripts/better_splitter.sh -i $temp_dir/.tmp_unzipped_input_${tag}.bed -o $temp_dir/.unzipped_input_after_split_${tag}.bed"
        rm_split_input=True
    else:
        new_text = "\ncall_script $scripts_dir/column_imputing_scripts/better_splitter.sh -i $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed -o $temp_dir/.unzipped_input_after_split_${tag}.bed"
        
    new_text += " -c $chromInfo_ref_file"    
    new_text += " -ts " + " ".join([ "\""+i+"\"" for i in all_split_args ])
    unique_split_idx = {i.split("-")[0] for i in all_split_args}
    new_text += " -dg " + " ".join([ "'"+config_dict[f"SPLIT_CHARACTERS_{i+1}"]+"'" for i in range(len(unique_split_idx)) ])
    new_text += " --is_base_one " if config_dict["IS_BASE_ONE"] else ""
    new_text += better_splitter_args
    
    new_text += "\n"
    new_text += "mv $temp_dir/.unzipped_input_after_split_${tag}.bed $temp_dir/.unzipped_input_w_chr_pos_${tag}.bed\n"
    if rm_split_input: new_text += "rm $temp_dir/.tmp_unzipped_input_${tag}.bed\n"

    workflow_step_dict = {
        "better_splitter_script_required":1,
        "better_splitter_var_in_file": "$temp_dir/.tmp_unzipped_input_${tag}.bed",
        "better_splitter_var_out_file": "$temp_dir/.unzipped_input_after_split_${tag}.bed",
        "better_splitter_var_chrom_info_file": "$chromInfo_ref_file",
        "better_splitter_var_to_extract": " ".join([ "\""+i+"\"" for i in all_split_args ]),
        "better_splitter_var_delimiter_groups": " ".join([ "'"+config_dict[f"SPLIT_CHARACTERS_{i+1}"]+"'" for i in range(len(unique_split_idx)) ]),
        "better_splitter_var_chromosome_idx": chrom_idx_arg,
        "better_splitter_var_chr_start": chrom_start_arg,
        "better_splitter_var_is_base_one" : " --is_base_one " if config_dict["IS_BASE_ONE"] else ""
    }


    return new_text, workflow_step_dict
