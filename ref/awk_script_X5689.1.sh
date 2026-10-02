#!/bin/script
SCRIPT_DESCRIPTION="This awk script is generated via hipFG_root/src/write_awk.py. It functions to rearrange columns to match a desired output. For QTLs, it additionally will ensure test statistics and allele frequencies always correspond to the test allele."
echo -n "" > $2
LC_ALL=C awk 'BEGIN{FS="\t";OFS="\t"}{chromStart=$10; og_ref="NR"; og_alt="NR"; chrom=$9; chromEnd=chromStart+1; variant_id="NR"; pval=(10^($4)); target_strand=$17; ref=$15; 
alt=$16; target_gene_symbol=$19; target_ensembl_id=$21; target=$6; z_score_non_ref="NR"; beta_non_ref="NR"; beta_se_non_ref="NR"; FDR=$22; non_ref_af="NR"; qtl_dist_to_target=$20; 
QC_info=$14; if ($5=="") { $5="NR"}; if ($5=="") { $5="NR"}; if ($5=="") { $5="NR"}; if ($5=="") { $5="NR"}; if ($5=="") { $5="NR"}; if ($5=="") { $5="NR"}; user_input=("MarkerName=" $1 ";Allele1=" $2 ";Allele2=" $3 ";log(P)=" $4 ";rsID=" $5 ";target=" $7 ";uniprot_id=" $8); tested_allele=$2; other_allele="NR"; EAF="NR"; 
A1=$11; A2=$12; TARGET_CHROM="NR"; TARGET_START="NR"; TARGET_END="NR"; chr_colon_pos=$13; gc_target_strand=$17; gc_target_gene_coord=$18; gc_target_gene_symbol=$19; gc_qtl_dist_to_target=$20; 
gc_target_ensembl_id=$21; target_info=("gc_target_gene_coord=" gc_target_gene_coord)


# get the new rsid
if (match(QC_info,/dbSNP_rsid=rs[0-9]+/)){
    variant_id=substr(QC_info,RSTART+9,RLENGTH-9)
}

## save a default variant identifier if no valid rsid is selected
variant_id=(chrom ":" chromStart+1 ":"  ref ":" alt)

print chrom,chromStart,chromEnd,variant_id,pval,target_strand,ref,alt,target_gene_symbol,target_ensembl_id,target,z_score_non_ref,beta_non_ref,beta_se_non_ref,FDR,non_ref_af,qtl_dist_to_target,QC_info,target_info,user_input}' $1 >> $2

