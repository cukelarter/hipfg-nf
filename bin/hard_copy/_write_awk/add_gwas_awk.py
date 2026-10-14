#!/usr/bin/env python3
import logging
import sys

logger = logging.getLogger(__name__)

#TODO: combine QTL and GWAS versions of this function
def add_gwas_awk(config_dict, full_header_dict, dict_to_use, ordered_keys):
    """Include additional changes to the awk script specific to GWAS datasets"""
    ## to calculate non_ref_af, if not explicitly provided, must have AC and AN.
    if config_dict.get("CALC_AF",False):
        if not (("ac" in full_header_dict) and ("an" in full_header_dict)):
            logger.error("For hipFG to calculate the minor allele frequency, the minor allele count (AC) and total allele number (AN) must be provided.")
            sys.exit(1)
        dict_to_use["non_ref_af"]="{}/${}".format(full_header_dict["ac"], full_header_dict["an"]) # not necessarily required columns

    if dict_to_use["non_ref_af"]=="\"NR\"":
        dict_to_use["non_ref_af"]="\"NULL\""
    
    if (config_dict.get("PVALUE_STRATEGY","NR")=="raise10"):
        dict_to_use["pval"] = "(10^(${}))".format(dict_to_use["pval"])

    ## get indexes for dbSNP values
    cols_section = "; ".join([ f"{i}=${dict_to_use[i]}" for i in ordered_keys ])
    cols_section = cols_section.replace("$(", "(")
    cols_section = cols_section.replace(";;", ";")
    cols_section = cols_section.replace("$NA", "\"NA\"")
    cols_section = cols_section.replace("$\"\"", "\"\"")

    stats_w_quotes= (1 if "\"" in dict_to_use["z_score"] else 0) + (1 if "\"" in dict_to_use["effect_size"] else 0) + (1 if "\"" in dict_to_use["effect_size_se"] else 0)
    if stats_w_quotes < 2:
        sign_fix_section="""if (QC_flags ~ /EFFECT_STATS_SIGN_CHANGED/) {{
    effect_size = -1 * effect_size
    z_score = -1 * z_score{}
}}
OR=exp(effect_size)
""".format("\n\tnon_ref_af=1-EAF" if ("EAF" in full_header_dict) else "",)
    else:
        sign_fix_section=""

    bed_schema_use = config_dict["bed schema"].replace(";",",")

    custom_cols_defined = len([ i for i in config_dict if "custom_col" in i ])
    if custom_cols_defined > 0:
        bed_schema_use += ",user_input"

    if config_dict["DO_PVALUE_ONLY"]:
        bed_schema_use = "chrom,position,variant_id,ref,alt,pval,rsid"

    awk_script="""#!/bin/script
SCRIPT_DESCRIPTION="This awk script is generated via hipFG_root/src/write_awk.py. It functions to rearrange columns to match a desired output. For QTLs, it additionally will ensure test statistics and allele frequencies always correspond to the test allele."

\nLC_ALL=C awk 'BEGIN{{FS="\\t";OFS="\\t";
if (ARGC==3) {{
    out_f=ARGV[2]
}} else {{
    out_f_snp=ARGV[2]
    out_f_indel=ARGV[3]
}}
}}{{
if (FILENAME!=ARGV[1]) exit;
{}

{}
{}

## save a default variant identifier if no valid rsid is selected
position += 1
variant_id=(chrom ":" position ":"  ref ":" alt)
if (ARGC==3) {{
    print {} > out_f
}} else {{
    if (length(ref)==1 && length(alt)==1) {{
        print {} > out_f_snp
    }} else {{
        print {} > out_f_indel
    }}
}}
}}' $@

""".format(cols_section, # definitions at the top of the awk file
    "\nnon_ref_af=EAF" if ("EAF" in full_header_dict) else "",
    sign_fix_section,
    bed_schema_use, bed_schema_use, bed_schema_use) # columns to be in output, after 'print' command

    return awk_script
