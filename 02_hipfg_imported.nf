/*
	Translate hipFG auto pipeline to NextFlow format
	Focusing on bare-bones implementation with minimal changes
	Expansion later, once one file is able to run to completion
*/
include { UNZIP_INPUT; SPLITTER; SORT_COLUMNS; COMPARE_REF_TO_DBSNP_CHRPOS; 
			GENCODE_ANNOT; GET_FDRS; JOIN_MULTI_COLS; RUN_AWK_SCRIPT;  
			FILTER_BY_FDR; FINAL_SORT; ZIP_AND_TABIX} from './modules/hipfg_nf/hipfgnf/run_processes'

workflow {
	// Intake input files
	input_files = channel.fromPath("pipeline_input.csv")
		.splitCsv(header:true)
		.map { row -> tuple(row.tag,file(row.input_filepath)) } 
	// input_files.view()

	UNZIP_INPUT(input_files)
	// UNZIP_INPUT.out.view()

	SPLITTER(UNZIP_INPUT.out)
	// SPLITTER.out.view()

	SORT_COLUMNS(SPLITTER.out)
	// SORT_COLUMNS.out.view()
	
	COMPARE_REF_TO_DBSNP_CHRPOS(SORT_COLUMNS.out)
	// COMPARE_REF_TO_DBSNP_CHRPOS.out.view()

	GENCODE_ANNOT(COMPARE_REF_TO_DBSNP_CHRPOS.out)
	GET_FDRS(COMPARE_REF_TO_DBSNP_CHRPOS.out)
	
	// join output to feed into join_multi_cols
	join_files = COMPARE_REF_TO_DBSNP_CHRPOS.out.join(GENCODE_ANNOT.out).join(GET_FDRS.out)
	// join_files.view()
	JOIN_MULTI_COLS(join_files)
	// JOIN_MULTI_COLS.out.view()

	// awk script is generated in pre-run, look to merging later
	RUN_AWK_SCRIPT(JOIN_MULTI_COLS.out)
	// RUN_AWK_SCRIPT.out.view()

	FILTER_BY_FDR(RUN_AWK_SCRIPT.out)

	// join for tabix and zipping all and split columns
	join_all_signif_files = RUN_AWK_SCRIPT.out.join(FILTER_BY_FDR.out)
	// join_all_signif_files.view()

	FINAL_SORT(join_all_signif_files)
	ZIP_AND_TABIX(FINAL_SORT.out)
	// ZIP_AND_TABIX.out.view()

}