#!/usr/bin/env python3
import logging
import os
import sys

logger = logging.getLogger(__name__)  

def impute_effect_stats(new_awk_dict, run_mode="qtl"):
    imputed, imputed_stat=False, None
    
    effect_dict = { "beta-qtl":"beta_non_ref",
        "beta_se-qtl":"beta_se_non_ref",
        "z_score-qtl":"z_score_non_ref",
        "beta-gwas":"effect_size",
        "beta_se-gwas":"effect_size_se",
        "z_score-gwas":"z_score",
    }
    try:
        if new_awk_dict.get(effect_dict["z_score-"+run_mode], "NR") == "NR": # beta_se=beta/z-score
            imputed, imputed_stat = True, "z_score"
            new_awk_dict[effect_dict["z_score-"+run_mode]] = "{}/${}".format(int(new_awk_dict[effect_dict["beta-"+run_mode]]), int(new_awk_dict[effect_dict["beta_se-"+run_mode]]))
        if new_awk_dict[effect_dict["beta-"+run_mode]] == "NR": 
            imputed, imputed_stat = True, "beta"
            new_awk_dict[effect_dict["beta-"+run_mode]] = "{}*${}".format(int(new_awk_dict[effect_dict["z_score-"+run_mode]]), int(new_awk_dict[effect_dict["beta_se-"+run_mode]]))
        if new_awk_dict[effect_dict["beta_se-"+run_mode]] == "NR":
            imputed, imputed_stat = True, "beta_se"
            new_awk_dict[effect_dict["beta_se-"+run_mode]] = "{}/${}".format(int(new_awk_dict[effect_dict["beta-"+run_mode]]), int(new_awk_dict[effect_dict["z_score-"+run_mode]]))
    except ValueError:
        logger.error("Non-number passed to Z-score, beta, or beta-se calculation. If assigning static values, please assign to all three!")
        sys.exit(1)
    
    if run_mode=="gwas" and new_awk_dict.get("OR", "NR") == "NR":
            imputed, imputed_stat = True, "OR"
            new_awk_dict["OR"] = "exp(effect_size)"
            logger.info("Autocalculating OR from beta using exp(beta_non_ref) (after correction.)")
    
    if imputed:    
        all_stats=("z_score","beta","beta_se")
        logger.info("Autocalculating {} in {} data from {} and {}.".format(imputed_stat, run_mode, next(effect_dict[i+"-"+run_mode] for i in all_stats if i!=imputed_stat), [effect_dict[i+"-"+run_mode] for i in all_stats if i!=imputed_stat][1]))

    return new_awk_dict

def handle_qtls(new_awk_dict, awk_dict, config_dict, header_list, input_df, is_simple_mdt):
    scripts_req=[]
    max_col = len(header_list)
    ## once a combination is specified, A1 and A2 must be different. ref and alt must be different. 
    if new_awk_dict["tested_allele"] != "NR" and new_awk_dict["tested_allele"] == new_awk_dict["other_allele"]:
            logger.error("'tested_allele' and 'other_allele' cannot be the same column for QTLs!")
            sys.exit(1)
    
    if new_awk_dict.get("A1", "NR") != "NR" and new_awk_dict["A1"] == new_awk_dict["A2"]:
            logger.error("'A1' and 'A2' cannot be the same column for QTLs!")
            sys.exit(1)
    
    if new_awk_dict["ref"] != "NR":
        if new_awk_dict["ref"] == new_awk_dict["alt"]:
            logger.error("'ref' and 'alt' cannot be the same column for QTLs!")
            sys.exit(1)
        if new_awk_dict["tested_allele"] == new_awk_dict["other_allele"]:
            logger.error("The 'tested' allele cannot be the same as the 'other' allele.")
            sys.exit(1)

    imputed, imputed_stat=False, None
    try:
        logger.info(f"Column Indices, Z: {new_awk_dict['z_score_non_ref']}, Beta: {new_awk_dict['beta_non_ref']}, Beta_se: {new_awk_dict['beta_se_non_ref']}")
        if new_awk_dict["z_score_non_ref"] == "NR": # beta_se=beta/z-score
            imputed, imputed_stat = True, "z-score"
            new_awk_dict["z_score_non_ref"] = "{}/${}".format(int(new_awk_dict["beta_non_ref"]), int(new_awk_dict["beta_se_non_ref"]))
        if new_awk_dict["beta_non_ref"] == "NR": 
            imputed, imputed_stat = True, "beta"
            new_awk_dict["beta_non_ref"] = "{}*${}".format(int(new_awk_dict["z_score_non_ref"]), int(new_awk_dict["beta_se_non_ref"]))
        if new_awk_dict["beta_se_non_ref"] == "NR":
            imputed, imputed_stat = True, "beta_se"
            new_awk_dict["beta_se_non_ref"] = "{}/${}".format(int(new_awk_dict["beta_non_ref"]), int(new_awk_dict["z_score_non_ref"]))
    except ValueError:
        logger.error("Non-number passed to Z-score, beta, or beta-se calculation. If assigning static values, please assign to all three!")
        sys.exit(1)
    
    if imputed:    
        all_stats=("z-score","beta","beta_se")
        logger.info(f"Autocalculating {imputed_stat} in QTLs from {next(i for i in all_stats if i!=imputed_stat)} and {[i for i in all_stats if i!=imputed_stat][1]}.")

   
    ## account for any columns to be split:
    splitter_fields = [ i for i in config_dict if "SPLIT_CHARACTERS" in i ]
    
    # better splitter will be used to extract chr:pos if its called at all
    scripts_req.append("chr_colon_pos")
    if len(splitter_fields)==0:
        new_awk_dict["chr_colon_pos"] = str(max_col+1)
        max_col += 1
        
    # want to rank these by appearance in input data...
    ordered_outfields={}
    if len(splitter_fields)>0: # determine how many columns are to be derived from splitting columns, and account for those additional columns here. 
        scripts_req.append("position_splitter")
        vals_from_split = { i:False for i in new_awk_dict }
        
        for header_col in header_list:
            in_fields_using_col = [ k for k in config_dict if header_col+"-split" in str(config_dict[k]) ]
            out_fields_using_col = [ k for k in in_fields_using_col if str(config_dict[k]).index(header_col+"-split")==0 ]
            in_fields_using_col = [ config_dict[k] for k in in_fields_using_col if str(config_dict[k]).index(header_col+"-split")==0 ] # making sure this isn't matching a column that fits inside another
            
            if len(out_fields_using_col):
                split_nums = [ i[i.index("-split")+6:] for i in in_fields_using_col ]
                
                out_to_num_map = { out_fields_using_col[i]:split_nums[i] for i in range(len(split_nums)) }
                split_nums = { int(i) for i in split_nums }
                split_nums = sorted(split_nums)
                ## then go through each variable assigned to the column and subcolumn combination, assign awk indexes in ascending order. 
                for out_idx in split_nums:
                    out_fields_with_num = [ i for i in out_to_num_map if out_to_num_map[i]==str(out_idx) ]
                    for out_fields in out_fields_with_num:
                        new_awk_dict[out_fields] = str(max_col+1)
                        vals_from_split[out_fields] = True
                    max_col += 1
                    ordered_outfields[max_col] = out_fields_with_num
        
        scripts_req.append("chr_colon_pos_via_position_splitter")
        new_awk_dict["chr_colon_pos"] = str(max_col+1)
        max_col += 1

    config_dict["splitting_fields"] = ordered_outfields

    tested_and_other = (config_dict["tested_allele"] != "NR") and (config_dict.get("other_allele", "NR") != "NR")
    ref_alt_other = (config_dict.get("ref","NR") != "NR") and (config_dict.get("alt","NR") != "NR") and (config_dict["tested_allele"] != "NR")
    a1_a2_tested = (config_dict.get("A1","NR") != "NR") and (config_dict.get("A2","NR") != "NR") and (config_dict["tested_allele"] != "NR")

    if not (tested_and_other or ref_alt_other or a1_a2_tested):
        logger.error("QTL data must have ref+alt+tested_allele, A1+A2+tested_allele, or tested_allele+other_allele assigned.")
        sys.exit(1)

    # additional xQTL adjustments: always use the looked up variant, ref, alt, and strand. Also update signs of statistics using these. 
    new_awk_dict["og_ref"] = new_awk_dict["ref"]
    new_awk_dict["og_alt"] = new_awk_dict["alt"]

    # # add columns for dbSNP and HGNC information. This assumes that the dbSNP joining happens before HGNC joining.
    new_awk_dict["QC_info"] = str(max_col+1)
    new_awk_dict["ref"] = str(max_col+2)
    new_awk_dict["alt"] = str(max_col+3)
    max_col += 3
    scripts_req.append("dbSNP")

    ## try making a generalizable get_target_info section
    target_cols = []
    
    ## for gencode annot step, need to have lookup_col selected OR target_table specified (done below)
    if config_dict.get("LOOKUP_COL")!=None:
        scripts_req.append("HGNC")
        target_cols = ["gc_target_strand", "gc_target_gene_coord", "gc_target_gene_symbol", 
            "gc_qtl_dist_to_target", "gc_target_ensembl_id"] 

    ## if target table specified for target_annot or lookup_target_intervals scripts
    to_rm_ls = [] # columns not to expect from target annotation. Remove from counting.
    
    ## when target-table is assigned
    if input_df.get("target_table", "NR") != "NR":
        scripts_req.append("HGNC")
        # out_strand,out_coord,out_symbol,my_dist,out_ensembl_id,out_flag,this_tt_strand,this_tt_coord,this_tt_gene_sym,tt_based_dist,this_tt_ensembl,tt_pair_str
        target_cols = target_cols + ["tt_target_strand", "tt_target_coord", "tt_target_gene_symbol", "tt_qtl_dist_to_target", "tt_target_ensembl_id"]
        target_cols = target_cols + (["tt_input_fields"] if config_dict.get("TARGET_TABLE_keep_all", "f") else [])
    
        ## partition + target_table special case
        if (((config_dict.get("LOOKUP_COL")!=None) and (config_dict.get("LOOKUP_TYPE")!=None)) or \
            (config_dict.get("LOOKUP_TARGET_SPAN", "f"))):
            for i in ["TARGET_TABLE_gene_strand_col", "TARGET_TABLE_gene_chr_col", "TARGET_TABLE_gene_start_col", "TARGET_TABLE_gene_sym_col",
                "TARGET_TABLE_gene_end_col", "TARGET_TABLE_ensembl_col","TARGET_TABLE_is_base_one"]:
                if (i in config_dict) == False:
                    logger.error(f"Must provide {i} in the File Config if using the target_table option. You may leave the right-hand-side blank.")
                    sys.exit(1)
    
    ## for lookup target intervals
    if (config_dict.get("ADD_SPAN_TO_TARGET", "f")):
        if config_dict.get("TARGET_CHROM") == None or config_dict.get("TARGET_START") == None and \
                input_df.get("target_table", "NR") == "NR" or \
                config_dict.get("TARGET_TABLE_gene_chr_col", "NR") == "NR" or \
                config_dict.get("TARGET_TABLE_gene_start_col", "NR") == "NR":
            
                logger.error("To include the target's span please specify TARGET_CHROM and TARGET_START or use a TARGET_TABLE.")
                sys.exit(1)
        if config_dict.get("TARGET_END") == None:
            new_awk_dict["TARGET_END"] = new_awk_dict["TARGET_START"]+"+1"
        if new_awk_dict.get("TARGET_CHROM", "NR") != "NR":
            new_awk_dict["new_target"] = "({} ${} \":\" ${} \"-\" ${} \":\" ${})".format("\"chr\"" if config_dict["CHR_IS_NUM"]=="true" else "", 
                new_awk_dict["TARGET_CHROM"], new_awk_dict["TARGET_START"], 
                new_awk_dict["TARGET_END"], new_awk_dict["target"])
        else:
            new_awk_dict["new_target"] = "(tt_target_coord \":\" ${})".format(new_awk_dict["target"])
            
    if config_dict.get("LOOKUP_TARGET_SPAN", "f"):
        scripts_req.append("genome_partition")
        
        # best_strand,best_coord,best_sym,best_ens,target_strand,target_coord,target_sym,target_ens,qtl_dist
        target_cols = target_cols+["partition_coord", "partition_target_gene_symbol", "partition_target_ensembl_id",
                "partition_coord_full", "partition_target_gene_symbol_full", "partition_target_ensembl_id_full",
                "partition_qtl_dist_to_target", "partition_element_type"]

    if (config_dict.get("TARGET_TABLE_gene_chr_col", "")!="") and (config_dict.get("TARGET_TABLE_gene_start_col", "")!=""):
        config_dict["TARGET_TABLE_qtl_dist_placeholder"] = "calculated"
    
    tt_dict = {"tt_target_strand":"TARGET_TABLE_gene_strand_col",
    "tt_qtl_dist_to_target":"TARGET_TABLE_qtl_dist_placeholder",
    "tt_target_coord":"TARGET_TABLE_qtl_dist_placeholder",
    "tt_target_gene_symbol":"TARGET_TABLE_gene_sym_col",
    "tt_target_ensembl_id":"TARGET_TABLE_ensembl_col"}

    for i in to_rm_ls:
        try:
            target_cols.remove(i)
        except ValueError:
            pass

    target_info_field = "(\""
    for target_idx, new_target_col in enumerate(target_cols):
        new_awk_dict[new_target_col] = str(max_col + target_idx + 1)
        # skip target table fields that dont exist
        if (new_target_col[:3] == "tt_") and new_target_col != "tt_input_fields" and config_dict.get(tt_dict[new_target_col], "")=="":
                continue
        skip_field=False
        for redundant_target_field in ("target_gene_symbol", "target_strand", "qtl_dist_to_target", "target_ensembl_id"):
            gc_red="gc_" + redundant_target_field
            tt_red="tt_" + redundant_target_field
            ## skip printing gc field if no corresponding tt field exists (it will already be printed in primary column)
            if (new_target_col == gc_red) and not (tt_red in target_cols):
                skip_field=True
            ## skip tt_ field since it defaults to being printed to front
            if (new_target_col == tt_red):
                skip_field=True
        if skip_field: continue


        if (new_target_col[:3] == "gc_") and (config_dict.get("LOOKUP_TYPE")==None):
            continue
                
        target_info_field += f"{new_target_col}=\" {new_target_col} \";"
    
    
    target_info_field = target_info_field[:-3] + ")"
    new_awk_dict["target_info"] = target_info_field
    max_col += len(target_cols)

    ## target info fields priority: provided > target-table > gencode >  partition
    for target_info_col in ["qtl_dist_to_target", "target_strand", "target_gene_symbol", "target_ensembl_id"]:
        if new_awk_dict.get(target_info_col, "NR") == "NR":
            if "partition_"+target_info_col in target_cols:
                if target_info_col=="target_strand": continue
                new_awk_dict[target_info_col] = new_awk_dict["partition_"+target_info_col]
            if ("gc_"+target_info_col in target_cols) and (config_dict.get("LOOKUP_TYPE")!=None):
                new_awk_dict[target_info_col] = new_awk_dict["gc_"+target_info_col]
            
            if ("tt_"+target_info_col in target_cols) and (config_dict.get(tt_dict.get("tt_"+target_info_col, ""), "")!=""):
                new_awk_dict[target_info_col] = new_awk_dict["tt_"+target_info_col]

    if new_awk_dict["target_strand"]=="NR": new_awk_dict["target_strand"]="\".\""
    if new_awk_dict["qtl_dist_to_target"]=="NR": new_awk_dict["qtl_dist_to_target"]="\".\""

    # add specific columns if needed
    if new_awk_dict.get("FDR", "NR") == "NR" and config_dict.get("CALC_FDR", "") == "":
        logger.warning("FDR not provided and CALC_FDR not explicit. Setting CALC_FDR=true!")
        config_dict["CALC_FDR"] = "true"

    if new_awk_dict.get("FDR", "NR") == "NR" and config_dict.get("CALC_FDR",True):
        new_awk_dict["FDR"] = str(max_col+1)
        max_col += 1
        scripts_req.append("FDR")
    elif (new_awk_dict.get("FDR", "NR") == "NR") and not config_dict.get("CALC_FDR", False): # TODO: this "not" "False" is a little sus
        new_awk_dict["FDR"] = "\".\""
                
    return scripts_req, new_awk_dict, config_dict

def handle_interactions(new_awk_dict, awk_dict, config_dict, header_list, input_df, is_simple_mdt):
    """
    Do the checks and dictionary adjustments required for chromatin interactions
    """
    scripts_req=[]
    max_col = len(header_list)
    # out_path = os.path.join(input_df["temp_directory"], "run_logs", "hipFG_script_log_{}.txt".format(input_df["fileid"]))
    # logger = logger.setup_logger(out_path, os.path.basename(__file__), input_df["date_key"], config_dict["verbose_mode"])
    
    if not ("value_description" in input_df) and is_simple_mdt=="False":
        logger.error("\"value description\" must be provided for bed4+19 interact data! E.g., peakachu probability or interaction strength.")
        sys.exit(1)

    if awk_dict.get("score","NR")=="NR":
        if not (config_dict.get("SCORE_STRATEGY", "NR") in ("log", "multiply")):
            logger.error("SCORE_STRATEGY must be provided to obtain score from value. Options: log, multiply.")
            sys.exit(1)
        if config_dict["SCORE_STRATEGY"]=="log":
            logger.info("Using score strategy=log: score = -log(value). This is typically used when value is a pvalue or qval.")
        if config_dict["SCORE_STRATEGY"]=="multiply":
            logger.info("Using score strategy=log: score = value*1000. This is used when value is a confidence in binding, e.g., RF score.")
        
    #### TESTING to add splitting option to chromatin interactions
    splitter_fields = [ i for i in config_dict if "SPLIT_CHARACTERS" in i ]
    
    # want to rank these by appearance in input data...
    ordered_outfields={}
    if len(splitter_fields)>0: # determine how many columns are to be derived from splitting columns, and account for those additional columns here. 
        scripts_req.append("position_splitter")
        
        for header_col in header_list:
            in_fields_using_col = [ k for k in config_dict if header_col+"-split" in str(config_dict[k]) ]
            out_fields_using_col = [ k for k in in_fields_using_col if str(config_dict[k]).index(header_col+"-split")==0 ]
            in_fields_using_col = [ config_dict[k] for k in in_fields_using_col if str(config_dict[k]).index(header_col+"-split")==0 ] # making sure this isn't matching a column that fits inside another
            
            if len(out_fields_using_col):
                split_nums = [ i[i.index("-split")+6:] for i in in_fields_using_col ]
                
                out_to_num_map = { out_fields_using_col[i]:split_nums[i] for i in range(len(split_nums)) }
                split_nums = { int(i) for i in split_nums }
                split_nums = sorted(split_nums)
                ## then go through each variable assigned to the column and subcolumn combination, assign awk indexes in ascending order. 
                for out_idx in split_nums:
                    out_fields_with_num = [ i for i in out_to_num_map if out_to_num_map[i]==str(out_idx) ]
                    for out_fields in out_fields_with_num:
                        new_awk_dict[out_fields] = str(max_col+1)
                    max_col += 1
                    ordered_outfields[max_col] = out_fields_with_num

    # adding new values to new_awk_dict
    
    ## here is where numbers get added to the awk_dict so that we have places to put values in complete_interact. 
    ## need to update with the new argument numbers from the better_splitter
    vals_to_get = ["input_dat", "name_info", "exp", "color", "sourceName", "sourceStrand", "targetName", "targetStrand", "new_score", "new_value", "new_attr_genes", "new_name_genes"]
    missing_vals = [ i for i in vals_to_get if awk_dict.get(i, "NR")=="NR" and ("-split" in config_dict.get(i, "")) == False]
    
    additions_to_awk_dict = { val:str(max_col+idx) for idx, val in enumerate(missing_vals) }
    additions_to_awk_dict["cell_type"] = input_df.get("cell_type", "NA")
    additions_to_awk_dict["data_source"] = input_df.get("source_name", input_df.get("data_source", "NA"))
    additions_to_awk_dict["SCORE_STRATEGY"] = config_dict.get("SCORE_STRATEGY", "NR")
    max_col += len(missing_vals)
    new_awk_dict.update(additions_to_awk_dict)

    ## add custom fields to interactionAttr field. 
    new_labels=";".join(["\"{}=\"${}".format(k.replace("attr_label_", ""), new_awk_dict[k]) for k in awk_dict if "attr_label" in k])
    new_labels += "\";\"" if new_labels != "" else ""
    new_awk_dict["interactionAttr"]= "("+new_labels + "new_attr_genes)".replace("\"\"","")
    new_awk_dict["name"]= "(name_info \"|\" new_name_genes)"

    # make sure A and B are specified in individual columns. If not, this cannot be helped. 
    non_na_interactions = [ new_awk_dict[i] for i in ["sourceChrom","sourceStart","targetChrom","targetStart"] if (new_awk_dict[i] != "NR" or "-split" in config_dict[i]) ]

    if len(non_na_interactions) < 4:
        logger.error("Interaction data must have interaction coords for A and B specified!")
        sys.exit(1)
    # check A and B are specified in a set of interchanging columns. If not, throw flag to run reformatting script.
    non_na_split_interactions =  [ new_awk_dict[i] for i in ["anchorChrom", "anchorStart", "anchorEnd"] if new_awk_dict[i] != "NR" ]
    if len(non_na_split_interactions) < 3:
        logger.info("Throwing flag for interaction data reformatting.")
        scripts_req.append("reformat_interactions")

    config_dict["splitting_fields"] = ordered_outfields

    return scripts_req, new_awk_dict, config_dict

def handle_gwas(new_awk_dict, awk_dict, config_dict, header_list, input_df, is_simple_mdt):
    """
    Do the checks required of handling GWAS outputs. Derived from QTL checks above.
    These checks are very similar to handling QTLs, except all target information is removed
    """
    scripts_req=["NOT_TABIX"]
    
    max_col = len(header_list)
    
    out_path = os.path.join(input_df["temp_directory"], "run_logs", "hipFG_script_log_{}.txt".format(input_df["fileid"]))
    my_logger = logger.setup_logger(out_path, os.path.basename(__file__), input_df["date_key"], config_dict["verbose_mode"])
    
    ## once a combination is specified, A1 and A2 must be different. ref and alt must be different. 
    if new_awk_dict["tested_allele"] != "NR" and new_awk_dict["tested_allele"] == new_awk_dict["other_allele"]:
            my_logger.error("'tested_allele' and 'other_allele' cannot be the same column for QTLs!")
            sys.exit(1)
    
    if new_awk_dict.get("A1", "NR") != "NR" and new_awk_dict["A1"] == new_awk_dict["A2"]:
            my_logger.error("'A1' and 'A2' cannot be the same column for QTLs!")
            sys.exit(1)
    
    if new_awk_dict["ref"] != "NR":
        if new_awk_dict["ref"] == new_awk_dict["alt"]:
            my_logger.error("'ref' and 'alt' cannot be the same column for QTLs!")        
            sys.exit(1)
        if new_awk_dict["tested_allele"] == new_awk_dict["other_allele"]:
            my_logger.error("The 'tested' allele cannot be the same as the 'other' allele.")
            sys.exit(1)

    new_awk_dict = impute_effect_stats(new_awk_dict, "gwas")

    ## account for any columns to be split:
        ## account for any columns to be split:
    splitter_fields = [ i for i in config_dict if "SPLIT_CHARACTERS" in i ]
    
    # better splitter will be used to extract chr:pos if its called at all
    scripts_req.append("chr_colon_pos")
    if len(splitter_fields)==0:
        new_awk_dict["chr_colon_pos"] = str(max_col+1)
        max_col += 1
        
    # want to rank these by appearance in input data...
    ordered_outfields={}
    if len(splitter_fields)>0: # determine how many columns are to be derived from splitting columns, and account for those additional columns here. 
        scripts_req.append("position_splitter")
        vals_from_split = { i:False for i in new_awk_dict }
        
        for header_col in header_list:
            in_fields_using_col = [ k for k in config_dict if header_col+"-split" in str(config_dict[k]) ]
            out_fields_using_col = [ k for k in in_fields_using_col if str(config_dict[k]).index(header_col+"-split")==0 ]
            in_fields_using_col = [ config_dict[k] for k in in_fields_using_col if str(config_dict[k]).index(header_col+"-split")==0 ] # making sure this isn't matching a column that fits inside another
            
            if len(out_fields_using_col):
                split_nums = [ i[i.index("-split")+6:] for i in in_fields_using_col ]
                
                out_to_num_map = { out_fields_using_col[i]:split_nums[i] for i in range(len(split_nums)) }
                split_nums = { int(i) for i in split_nums }
                split_nums = sorted(split_nums)
                ## then go through each variable assigned to the column and subcolumn combination, assign awk indexes in ascending order. 
                for out_idx in split_nums:
                    out_fields_with_num = [ i for i in out_to_num_map if out_to_num_map[i]==str(out_idx) ]
                    for out_fields in out_fields_with_num:
                        new_awk_dict[out_fields] = str(max_col+1)
                        vals_from_split[out_fields] = True
                    max_col += 1
                    ordered_outfields[max_col] = out_fields_with_num
        
        scripts_req.append("chr_colon_pos_via_position_splitter")
        new_awk_dict["chr_colon_pos"] = str(max_col+1)
        max_col += 1

    config_dict["splitting_fields"] = ordered_outfields

    tested_and_other = (config_dict["tested_allele"] != "NR") and (config_dict.get("other_allele", "NR") != "NR")
    ref_alt_other = (config_dict.get("ref","NR") != "NR") and (config_dict.get("alt","NR") != "NR") and (config_dict["tested_allele"] != "NR")
    a1_a2_tested = (config_dict.get("A1","NR") != "NR") and (config_dict.get("A2","NR") != "NR") and (config_dict["tested_allele"] != "NR")

    if not (tested_and_other or ref_alt_other or a1_a2_tested):
        my_logger.error("QTL data must have ref+alt+tested_allele, A1+A2+tested_allele, or tested_allele+other_allele assigned.")
        sys.exit(1)

    # # add columns for dbSNP and HGNC information. This assumes that the dbSNP joining happens before HGNC joining.
    new_awk_dict["og_ref"] = new_awk_dict["ref"]
    new_awk_dict["og_alt"] = new_awk_dict["alt"]

    # # add columns for dbSNP and HGNC information. This assumes that the dbSNP joining happens before HGNC joining.
    new_awk_dict["QC_info"] = str(max_col+1)
    new_awk_dict["QC_flags"] = str(max_col+2)
    new_awk_dict["ref"] = str(max_col+3)
    new_awk_dict["alt"] = str(max_col+4)
    new_awk_dict["rsid"] = str(max_col+5)
    max_col += 5
    
    scripts_req.append("dbSNP")
     
    return scripts_req, new_awk_dict, config_dict