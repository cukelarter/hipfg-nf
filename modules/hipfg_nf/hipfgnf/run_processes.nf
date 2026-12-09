/*
 	* Module: hipfg_nf/hipfgnf
	Translate hipFG auto pipeline to NextFlow format
	Focusing on parameterized implementation
*/

process UNZIP_INPUT {
	// First step, unzip the input file
	// publishDir "temp", mode: 'copy' //,pattern: "*.bed"

	// Copy input files into temp directory, compared to default of symbolic links
	stageInMode 'copy'

	input:
	tuple val(tag), path(input_file), path(run_config_file)

	output:
	tuple val(tag), path("tmp_unzipped_input*.bed"), path("${run_config_file}"), path("hipfg_process_log_${tag}.txt")

	script:
	"""
	set -x			# logging
	# get task inputs
	bash ${workflow.projectDir}/bin/hipfg/src/unzip_input.sh ${run_config_file}
	# logging
	mkdir -p ${workflow.projectDir}/logs/${tag}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_01_unzip-input.log
	cp .command.log hipfg_process_log_${tag}.txt
	"""

}

process SPLITTER {
	// Split
	// NOT PARAMETERIZED YET!! SOME THINGS ARE MISSING!!!
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_temp_input), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("unzipped_input_w_chr_pos*.bed"), path(run_config_file), path(process_log)

	script:
	"""
	set -x
	# now run!
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/better_splitter.sh ${run_config_file}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_02_splitter.log
	cat .command.log >> ${process_log}
	"""
}

process SORT_COLUMNS {
	// Sort columns, duh
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_split_input), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("unzipped_input_w_chr_pos.bed"), path("${run_config_file}"), path(process_log)

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/sort_columns.sh ${run_config_file}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_03_sort-columns.log
	cat .command.log >> ${process_log}
	"""
}

process COMPARE_REF_TO_DBSNP_CHRPOS {
	// mouthful of a name, but DBSNP lookup and drop unfound variants
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_w_chr_pos), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path(unzipped_input_w_chr_pos), path("tmp_snps_ref_joined*.bed"), path("tmp_samtools_ref_seqs*.bed"), path("${run_config_file}"), path(process_log)

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/QC_scripts/compare_ref_to_dbSNP_chrPos.sh ${run_config_file}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_04_compare-ref-to-dbsnp-chrpos.log
	cat .command.log >> ${process_log}
	"""
}

process EVALUATE_LINES {
	// allele verification step after joining with dbsnp
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_w_chr_pos), path(tmp_snps_ref_joined), path(tmp_samtools_ref_seqs), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("tmp_new_refs_alts*.bed"), path("${run_config_file}"), path(process_log)

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/QC_scripts/evaluate_lines.sh ${run_config_file} 
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_05_evaluate-lines.log
	cat .command.log >> ${process_log}
	"""
}


process GENCODE_ANNOT {
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("new_hgnc_cols*.bed"), path(run_config_file), path("${process_log}_gencode")
	// process-specific log to avoid input name collision in join step
	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/gencode_annot.sh ${run_config_file}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_05_gencode-annot.log
	cat .command.log >> ${process_log}_gencode
	"""
}

process GET_FDRS {
	// Calculate FDRs
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(tmp_new_refs_alts), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("tmp_all_fdrs*.txt"), path(run_config_file), path("${process_log}_get_fdrs")
	// process-specific log to avoid input name collision in join step
	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/get_FDRs.sh ${run_config_file}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_06_get-fdrs.log
	cat .command.log >> ${process_log}_get_fdrs
	"""
}

process JOIN_MULTI_COLS {
	// Calculate FDRs
	// publishDir "temp", mode: 'copy'

	input:
	// tuple val(tag), path(tmp_new_refs_alts), path(new_hgnc_cols), path(tmp_all_fdrs), path(run_config_file)
	// tuple val(tag), path(files_to_join) // mutli-file join
	tuple val(tag), path(files_to_join), path(run_config_file), path(process_log_list)

	output:
	tuple val(tag), path("unzipped_input_preformat*.bed"), path(run_config_file), path("hipfg_process_log_${tag}.txt")

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/join_multi_cols.sh ${run_config_file}
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_07_join-multi-cols.log

	cat ${process_log_list} | sort -u | sort -t\$'\t' -k1,1 >> hipfg_process_log_${tag}.txt
	"""
	// bash ${params.scripts_dir}/column_imputing_scripts/join_multi_cols.sh ${files_to_join} ./unzipped_input_preformat_${tag}.bed
}

process RUN_AWK_SCRIPT {
	// run awk script, which is generated separately in hipFG command
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(unzipped_input_preformat), path(run_config_file), path(process_log), path(awk_script)

	output:
	tuple val(tag), path("formatted_output_${tag}.bed"), path(run_config_file), path(process_log)

	script:
	"""
	set -x
	bash ${awk_script} ${unzipped_input_preformat} ./formatted_output_${tag}.bed
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_08_run-awk-script.log
	cat .command.log >> ${process_log}
	"""
}

process FINAL_SORT {
	// final sort, based on defined column definitions
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(formatted_output), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("formatted_output_*bed"), path(run_config_file), path(process_log)


	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/wrapup_scripts/final_sort.sh ${formatted_output} ${run_config_file}
	
	if [[ ${formatted_output} == *"_2" ]] ; then
		mv ${formatted_output} \$(echo ${formatted_output} | rev | cut -d'_' -f2- | rev)
	fi

	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_10_final-sort.log
	cat .command.log >> ${process_log}
	"""
}

process FILTER_BY_FDR {
	// final sort, based on defined column definitions
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(formatted_output), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("formatted_output_${tag}_*bed"), path(run_config_file), path(process_log)


	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/wrapup_scripts/filter_by_fdr.sh ${formatted_output} ${tag} ${run_config_file}
	
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_9b_filter-by-fdr.log
	cat .command.log >> ${process_log}
	"""
}

process GZIP_FINAL {
	// final sort, based on defined column definitions
	// publishDir "temp", mode: 'copy'

	input:
	tuple val(tag), path(sorted_output), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("${sorted_output}.gz"), path(run_config_file), path(process_log)


	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/wrapup_scripts/gzip_final.sh ${sorted_output} ${run_config_file}
	
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_11_gzip-final.log
	cat .command.log >> ${process_log}
	"""
}

process TABIX_ON_ZIPPED {
	input:
	tuple val(tag), path(zipped_output), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("${zipped_output}.tbi"), path(run_config_file), path(process_log)

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/wrapup_scripts/tabix_on_zipped.sh ${zipped_output} ${run_config_file}
	
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_12_tabix-on-zipped.log
	cat .command.log >> ${process_log}
	"""

}

process COMPLETE_INTERACT {
	input:
	tuple val(tag), path(zipped_output), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("tmp_add_anchor_genes.bed"), path(run_config_file), path(process_log)

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/complete_interact.sh ${zipped_output} ${run_config_file}
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/complete_interact_2.sh tmp_remaining_fields.bed ${run_config_file}
	
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_3_complete_interact.log
	cat .command.log >> ${process_log}
	"""
}

process REFORMAT_INTERACTIONS {
	input:
	tuple val(tag), path(complete_interact_output), path(run_config_file), path(process_log)

	output:
	tuple val(tag), path("${complete_interact_output}_2"), path(run_config_file), path(process_log)

	script:
	"""
	set -x
	bash ${workflow.projectDir}/bin/hipfg/src/column_imputing_scripts/reformat_interactions.sh ${complete_interact_output} ${run_config_file}
	
	cp .command.log ${workflow.projectDir}/logs/${tag}/${tag}_4_reformat_interactions.log
	cat .command.log >> ${process_log}
	"""
}

