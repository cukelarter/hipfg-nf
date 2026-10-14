#!/usr/bin/env python3
import logging
import os
import shutil
import sys

logger = logging.getLogger(__name__)  

def get_script_end(input_df, final_script, header_idx_dict, awk_dict, config_dict, scripts_req, run_for_filer, is_simple_mdt):
    """
    Get the end steps of the pipeline, such as sorting, zipping and getting the metadata.
    """
    if config_dict["bed name"] == "bed3+17 qtl":
        if config_dict["SEPARATE_VARIANT_TYPES"]:
            type_tags=["_SNP","_OTHER"]
        else:
            type_tags=[""]
    else:
        type_tags=[""]
    
    new_script = "\n"
    
    for type_tag in type_tags:
        if final_script.format(type_tag) != f"$temp_dir/formatted_output_${{tag}}{type_tag}.bed":
            new_script += f"mv {final_script.format(type_tag)} $temp_dir/formatted_output_${{tag}}{type_tag}.bed\n"
    
    signifs=[""]
    schema_split = config_dict["bed schema"].split(";")
    
    if config_dict["bed name"] in ["bed3+17 qtl", "bed3+11 gwas"]:
        if config_dict["SEP_BY_SIGNIF"]:
            signif_val = float(config_dict["FDR_CUTOFF"])
            
            signifs=["_all"]
            for type_tag in type_tags:
                ## assign a default calc fdr value if fdr not provided
                if (config_dict.get("FDR","") != ""):
                    if config_dict["CALC_FDR"] :
                        logger.warning("CALC_FDR is true but FDR is already assigned! Using provided FDR.")
                    config_dict["CALC_FDR"]=False
                
                if (config_dict["CALC_FDR"] ) or config_dict.get("FDR","") != "": #filter by fdr if provided OR calculated
                    logger.info("Filtering outputs by false discovery rate (FDR)!")
                    out_level="significant"
                else:
                    logger.info("Filtering outputs by nominal significance p-value!")
                    out_level="nominally_significant"
                
                new_script += f"call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh {final_script.format(type_tag)} $temp_dir \"${{tag}}{type_tag}\" 15 {out_level} {signif_val}\n"
                logger.info("Splitting by significance!")

                if config_dict.get("CREATE_PVALUE_ONLY_FILE", False):
                    new_script += "call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh {} $temp_dir \"${{tag}}{}\" 15 {} {}\n".format(final_script.format(type_tag+"_pvalue_only"), type_tag+"_pvalue_only", out_level, signif_val)

            signifs.append("_"+out_level)
        
        ## add option to sep by nominal, forcing p-value. If FDR calculated, do both.    
        if config_dict["SEP_BY_NOMINAL"]:
            signif_val = float(config_dict["NOMINAL_CUTOFF"])

            if "_significant" in signifs:
                signifs = ["_all", "_nominally_significant", "_significant"]
            else:
                signifs = ["_all", "_nominally_significant"]

            for type_tag in type_tags:
                _signif_col = next( i+1 for i in range(len(schema_split)) if schema_split[i]=="pval" )
                out_level="nominally_significant"
                new_script += f"call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh {final_script.format(type_tag)} $temp_dir \"${{tag}}{type_tag}\" 5 {out_level} {signif_val}\n"
                logger.info("Splitting by nominal significance, in addition to FDR!")
                if config_dict["CREATE_PVALUE_ONLY_FILE"]:
                    new_script += "call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh {} $temp_dir \"${{tag}}{}\" 5 {} {}\n".format(final_script.format(type_tag+"_pvalue_only"), type_tag+"_pvalue_only", out_level, signif_val)
        
            signif_val = config_dict["NOMINAL_CUTOFF_2"]
            if signif_val != "none":
                signif_val = float(signif_val)
                signifs = ["_all", "_nominally_significant", "_significant"]
                for type_tag in type_tags:
                    _signif_col = next( i+1 for i in range(len(schema_split)) if schema_split[i]=="pval" )
                    out_level="significant"
                    new_script += f"call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh {final_script.format(type_tag)} $temp_dir \"${{tag}}{type_tag}\" 5 {out_level} {signif_val}\n"
                    logger.info("Splitting by a second p-value!")
                    if config_dict["CREATE_PVALUE_ONLY_FILE"]:
                        new_script += "call_script $scripts_dir/wrapup_scripts/filter_by_fdr.sh {} $temp_dir \"${{tag}}{}\" 5 {} {}\n".format(final_script.format(type_tag+"_pvalue_only"), type_tag+"_pvalue_only", out_level, signif_val)
    
        if signifs != [""]:
            for type_tag in type_tags:
                new_script += f"mv $temp_dir/formatted_output_${{tag}}{type_tag}.bed $temp_dir/formatted_output_${{tag}}{type_tag}_all.bed\n"
                if config_dict["CREATE_PVALUE_ONLY_FILE"] :
                    new_script += "mv $temp_dir/formatted_output_${{tag}}{0}.bed $temp_dir/formatted_output_${{tag}}{0}_all.bed\n".format(type_tag+"_pvalue_only")

    new_script += "\n"

    if (awk_dict.get("user_input", "") != "") and not ("user_input" in config_dict["bed schema"]):
        config_dict["bed schema"] += ";user_input"

    for signif in signifs:
        for type_tag in type_tags:
            strand_info = header_idx_dict.get("strand", header_idx_dict.get("target_strand", awk_dict.get("strand", awk_dict.get("target_strand", "NR"))))
            new_script += "call_script $scripts_dir/wrapup_scripts/final_sort.sh $temp_dir/formatted_output_${{tag}}{0}{1}.bed $temp_dir {2} $temp_dir/formatted_output_${{tag}}{0}{1}.bed \"{3}\"\n".format(type_tag, 
            signif, strand_info, config_dict["bed schema"].replace(";","+")) # do not add a header for interactions data
            if config_dict["bed name"] == "bed3+11 gwas":
                new_script = new_script.replace("+user_input", "+source_info")
                if config_dict["CREATE_PVALUE_ONLY_FILE"] :
                    new_script += "call_script $scripts_dir/wrapup_scripts/final_sort.sh $temp_dir/formatted_output_${{tag}}{0}{1}.bed $temp_dir {2} $temp_dir/formatted_output_${{tag}}{0}{1}.bed \"{3}\"\n".format(type_tag+"_pvalue_only", signif, strand_info, "chrom+position+variant_id+ref+alt+pval+rsid")


    ## zip the output
    new_script += "\n"
    for signif in signifs:
        for type_tag in type_tags:
            new_script += f"call_script $scripts_dir/wrapup_scripts/gzip_final.sh $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz\n"
            if config_dict["bed name"] == "bed3+11 gwas" and \
                config_dict["CREATE_PVALUE_ONLY_FILE"] :
                    new_script += "call_script $scripts_dir/wrapup_scripts/gzip_final.sh $temp_dir/formatted_output_${{tag}}{0}{1}.bed $temp_dir/formatted_output_${{tag}}{0}{1}.bed.gz\n".format(type_tag+"_pvalue_only", signif)

    ## index it with tabix. This assumes bed format and 0-indexed, which should be true. 
    new_script += "\n"
    if config_dict["bed name"] != "bed3+11 gwas":
        for signif in signifs:
            for type_tag in type_tags:
                new_script += f"call_script $scripts_dir/wrapup_scripts/tabix_on_zipped.sh $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz\n"
    
    new_script += "\n"
    for signif in signifs:
        for type_tag in type_tags:
            new_script += f"rm $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed\n"
            if config_dict["bed name"] == "bed3+11 gwas" and \
                config_dict["CREATE_PVALUE_ONLY_FILE"] :
                    new_script += "rm $temp_dir/formatted_output_${{tag}}{}{}.bed\n".format(type_tag+"_pvalue_only", signif)

    
    ## hierarchy
    dir_bedname=config_dict["bed name"]
    if dir_bedname[:4] == "bed ":
        dir_bedname=dir_bedname[4:]
    dir_bedname = dir_bedname.replace("+", "plus").replace(" ","_")

    new_script += "\n"

    index_sep=False
    hierarchy_list = [input_df.get("assay", "define_assay"), signifs, dir_bedname, input_df["genome_build"]]
    if config_dict["bed name"] == "bed3+11 gwas" and \
        config_dict["INDEX_INDELS_SEPARATE"]:
            logger.info("INDELs and SNPs will be indexed separately.")
            index_sep=True
            hierarchy_list = [input_df.get("assay", "define_assay"), signifs, type_tags, dir_bedname, input_df["genome_build"]]

    if input_df.get("additional_levels", "") != "":
        if "//" in input_df.get("additional levels", ""):
            logger.error("Additional Levels field cannot have an empty directory name.")
            sys.exit(1)
        all_add_levels = input_df.get("additional_levels", "").split("/")
        all_add_levels = [i for i in all_add_levels if i!=""]
        
        if (input_df.get("levels_after", "") != "") and (input_df.get("levels_after", "").lower() != "output directory"):
            split_level = input_df["levels_after"].lower()
            
            ## hard-code where to add new levels for now. Will want dynamic solution eventually
            if split_level == "assay":
                hierarchy_list = hierarchy_list[:1] + all_add_levels + hierarchy_list[1:]
            if split_level == "significance":
                hierarchy_list = hierarchy_list[:2] + all_add_levels + hierarchy_list[2:]
            if split_level == "variant type":
                hierarchy_list = hierarchy_list[:3] + all_add_levels + hierarchy_list[3:]
            if (split_level == "bed name") and not config_dict["INDEX_INDELS_SEPARATE"]:
                hierarchy_list = hierarchy_list[:3] + all_add_levels + hierarchy_list[3:]
            if (split_level == "bed name") and config_dict["INDEX_INDELS_SEPARATE"] :
                hierarchy_list = hierarchy_list[:4] + all_add_levels + hierarchy_list[4:]
            
        else:
            hierarchy_list = all_add_levels + hierarchy_list

    old_dirs = ["$output_dir"]
    for hier_level in hierarchy_list:
        if hier_level == [""]:
            continue
        
        new_dirs = []
        for old_dir in old_dirs:
            if type(hier_level) == list:
                for hier_member in hier_level:
                    if hier_member[1:]!="":
                        new_dirs.append(f"{old_dir}/{hier_member[1:]}")
            else:
                if hier_level!="":
                    new_dirs.append(f"{old_dir}/{hier_level}")
        old_dirs = new_dirs

    terminal_dirs=[]
    last_dir=""
    for old_dir in old_dirs:
        if old_dir != last_dir:
            new_script += f"mkdir -p {old_dir}\n".replace("//","/")
            terminal_dirs.append(old_dir)
        last_dir=old_dir

    ## finally move the output
    # <data source>_<assay>_<format (remove "bed ")>_<genome build>_<file ID>.bed
    new_script += "\n"
    all_out_files=[]
    output_file_number = 1

    if len(signifs)>1 or len(type_tags)>1:
        for signif in signifs:
            for type_tag in type_tags:
                if signif == "":
                    if (type_tag == "") or index_sep==False:
                        ## dont sep by signif or var-type
                        my_out_dir = terminal_dirs[0]
                    else:
                        my_out_dir = next( tdir for tdir in terminal_dirs if "/"+type_tag[1:]+"/" in tdir)
                else:
                    if (type_tag == "") or index_sep==False:
                        my_out_dir = next( tdir for tdir in terminal_dirs if "/"+signif[1:]+"/" in tdir)
                    else:
                        my_out_dirs = [ tdir for tdir in terminal_dirs if "/"+type_tag[1:]+"/" in tdir]
                        my_out_dir = next( tdir for tdir in my_out_dirs if "/"+signif[1:]+"/" in tdir)
                
                new_out_file=os.path.join(my_out_dir, "formatted_output_"+input_df["fileid"]+type_tag+signif+".bed.gz")
                all_out_files.append(new_out_file)
        
                new_script += f"echo mv $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz {my_out_dir}\n"
                new_script += f"mv $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz {my_out_dir}\n"
                if config_dict["bed name"] == "bed3+11 gwas" and \
                    config_dict["CREATE_PVALUE_ONLY_FILE"] :
                        new_out_file=os.path.join(my_out_dir, "formatted_output_"+input_df["fileid"]+type_tag+"_pvalue_only"+signif+".bed.gz")
                        new_script += "echo mv $temp_dir/formatted_output_${{tag}}{}{}.bed.gz {}\n".format(type_tag+"_pvalue_only", signif, my_out_dir)
                        new_script += "mv $temp_dir/formatted_output_${{tag}}{}{}.bed.gz {}\n".format(type_tag+"_pvalue_only", signif, my_out_dir)
                        all_out_files.append(new_out_file)
                        new_script += "call_script $scripts_dir/wrapup_scripts/get_size_and_stats.sh {}/formatted_output_${{tag}}{}{}.bed.gz {}\n".format(my_out_dir, type_tag+"_pvalue_only", signif, output_file_number)
                        new_script += "\n"
                        output_file_number += 1


                if not ("NOT_TABIX" in scripts_req):
                    new_script += f"echo mv $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz.tbi {my_out_dir}\n"
                    new_script += f"mv $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz.tbi {my_out_dir}\n"
    
                new_script += f"call_script $scripts_dir/wrapup_scripts/get_size_and_stats.sh {my_out_dir}/formatted_output_${{tag}}{type_tag}{signif}.bed.gz {output_file_number}\n"
                new_script += "\n"
                output_file_number += 1

    else:
        my_out_dir = terminal_dirs[0]
        if not ("NOT_TABIX" in scripts_req):
# TODO: Double-check if these f strings ar emessing up the tag or type tag
            new_script += f"echo mv $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz.tbi {my_out_dir}\n"
            new_script += f"mv $temp_dir/formatted_output_${{tag}}{type_tag}{signif}.bed.gz.tbi {my_out_dir}\n"
        
        new_script += f"echo mv $temp_dir/formatted_output_${{tag}}.bed.gz {my_out_dir}\n"
        new_script += f"mv $temp_dir/formatted_output_${{tag}}.bed.gz {my_out_dir}\n"
        all_out_files.append(os.path.join(my_out_dir, "formatted_output_"+input_df["fileid"]+type_tag+signif+".bed.gz"))
        
        if config_dict["bed name"] == "bed3+11 gwas" and \
            config_dict["CREATE_PVALUE_ONLY_FILE"] :
                new_script += f"echo mv $temp_dir/formatted_output_${{tag}}_pvalue_only.bed.gz {my_out_dir}\n"
                new_script += f"mv $temp_dir/formatted_output_${{tag}}_pvalue_only.bed.gz {my_out_dir}\n"
                all_out_files.append(os.path.join(my_out_dir, "formatted_output_"+input_df["fileid"]+"_pvalue_only"+".bed.gz"))
                new_script += f"call_script $scripts_dir/wrapup_scripts/get_size_and_stats.sh {my_out_dir}/formatted_output_${{tag}}_pvalue_only.bed.gz {output_file_number}\n"
                new_script += "\n"

        new_script += f"call_script $scripts_dir/wrapup_scripts/get_size_and_stats.sh {my_out_dir}/formatted_output_${{tag}}.bed.gz {output_file_number}\n"
        new_script += "\n"
    
    new_script += "\n"

    ## get the final metadata
    # add any extra columns as key-value pairs in track_description field
    # TODO: move these to external reference?
    expected_df_fields = ["fileid", "cell_type", "biosample_type", "input_file", 
        "output_directory", "temp_directory", "file_config", "init_config", "genome_build", 
        "data_source", "id_prefix", "assay", "output_type", "biosample_term_id", "encode_experiment_id",
        "downloaded_date", "download_date", "release_date", "biological_replicates", "technical_replicate","antibody",
        "project_url", "data_category_dict", "metadata_dict", "raw_file_url", "id_num", "life_stage", 
        "track_description", "date_key", "target_table", "additional_levels"]

    # remove quotes from provided fields
    for i in expected_df_fields:
        if type(input_df.get(i, ""))==str and "\"" in input_df.get(i, ""):
            input_df[i] = input_df[i].replace("\"", "")

    current_keys = list(input_df.keys())
    
    if not is_simple_mdt:
        for k in current_keys:
            if k not in expected_df_fields:
                if (k=="tissue_of_origin") and input_df[k]=="":
                    input_df[k] = "none"
                    continue
            
                new_val = input_df.get("track_description","")
                new_val = new_val + ";" + k + "=" + input_df[k]
                logger.info(f"Adding {k} as new key-value pair in Track Descriptions!")
                input_df["track_description"] = new_val
        input_df["track_description"] = input_df["track_description"].replace("\"","").replace("%","%%")

        if run_for_filer:
            acknowl_path=input_df["acknowledgements"]

            try:
                if "GADB" in input_df["output_directory"]:
                    acknowl_path=os.path.join("GADB/"+input_df["output_directory"][input_df["output_directory"].index("Annotationtracks"):], os.path.basename(acknowl_path))
                    _use_pre_acknowl_path = input_df["output_directory"][:input_df["output_directory"].index("GADB")]
                else:
                    acknowl_path=os.path.join("FILER2/"+input_df["output_directory"][input_df["output_directory"].index("Annotationtracks"):], os.path.basename(acknowl_path))
                    _use_pre_acknowl_path = input_df["output_directory"][:input_df["output_directory"].index("FILER2")]
            except ValueError:
                acknowl_path=os.path.join(input_df["output_directory"], os.path.basename(acknowl_path))
                logger.warning("for_filer mode set but Annotationtracks not found in output directory.")
            
            try:
                if (os.path.exists(os.path.join(input_df["output_directory"], os.path.basename(acknowl_path)))):
                    logger.warning("Previous acknowledgements file will be overwritten.")
                shutil.copyfile(input_df["acknowledgements"], 
                    os.path.join(input_df["output_directory"], os.path.basename(acknowl_path)))
            except FileNotFoundError:
                logger.error("Acknowledgements file does not exist.")
                sys.exit(1)
                
            input_df["track_description"] = ";".join([i for i in input_df["track_description"].split(";") if i.split("=")[0].lower() != "acknowledgements"])
            input_df["track_description"] = input_df["track_description"]+";acknowledgements="+acknowl_path

        if config_dict["bed name"] != "bed3+11 gwas":
            input_df["track_description"] = "Original Cell Type Name="+input_df["original_cell_type_name"]+input_df["track_description"]

            input_df["id_num"] = str(input_df["id_num"]).zfill(7)
            logger.info("dataset unique ID={}{}".format(input_df["id_prefix"].upper(), input_df["id_num"]))

            _out_files = ",".join([ f"$(echo $output_dir | sed 's/<my_allele_type>/{type_tag[1:]}/')/${{tag}}{type_tag}.bed.gz" for type_tag in type_tags ])
            new_script += "bash $scripts_dir/wrapup_scripts/get_metadata_row.sh \"{}\" {} $tag \"$temp_dir\" \"{}\" $celltypes_dict $assays $output_types $biosample_types_list $origin_to_tissue_dict $scripts_dir \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\" \"{}\"\n".format(",".join(all_out_files), input_df["input_file"], 
                ",".join(terminal_dirs),
                input_df["id_prefix"].upper(), input_df["id_num"], input_df["data_source"],
                input_df["output_type"], input_df["genome_build"], input_df["cell_type"].replace("\"",""), input_df["biosample_type"].replace("\"",""),
                input_df.get("biosample_term_id",""), input_df.get("encode_experiment_id",""), input_df.get("biological_replicates",""), input_df.get("technical_replicate",""),
                input_df.get("antibody",""), input_df["assay"].replace("\"",""), config_dict["bed name"], input_df.get("downloaded_date", input_df["download_date"]), 
                input_df["release_date"], input_df["project_url"], input_df.get("data_category", "NR"), input_df.get("raw_file_url", ""), input_df["track_description"], input_df["life_stage"].replace("\"", ""),
                run_for_filer, input_df.get("tissue_of_origin", "none"))
            
        out_files_str = ",".join(all_out_files)
        out_files_str = out_files_str.replace("$output_dir", input_df["output_directory"])

        if config_dict["bed name"] != "bed3+11 gwas":
            new_script += "\ncall_script $scripts_dir/wrapup_scripts/get_one_summary.sh {} \"{}\" ${{temp_dir}} \"{}\" {}\n".format(input_df["input_file"], 
                out_files_str,
                input_df["fileid"],
                config_dict["HAS_HEADER"])
    else:
        new_script += "echo \"Simple MDT provided! Skipping metadata steps.\""

    ## cleanup
    new_script += "\n"

    new_script += """
current_time=$(date +%s)
elapsed=$(echo "($current_time-$start_time)" | bc)
day_dur=$(echo "($current_time-$start_time)/(3600*24)" | bc) # automatically rounds down
hr_dur=$(echo "(($current_time-$start_time)/3600)%24" | bc | xargs printf "%02d")
min_dur=$(echo "(($current_time-$start_time)/60)%60" | bc | xargs printf "%02d")
sec_dur=$(echo "(($current_time-$start_time))%60" | bc | xargs printf "%02d")

## print the formatted time calculated above
echo ***FINAL ELAPSED TIME: $day_dur-$hr_dur:$min_dur:$sec_dur

exec 1>&3
exec 2>&4
"""

    new_script += """
echo Output data files from this run:
ls {}
""".format(" ".join(all_out_files))

    return new_script
