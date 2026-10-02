/*
	Build a conditional workflow, that intakes config and metadata, generates task list
	and leverages task list to determine what gets run
*/

include { UNZIP_INPUT; SPLITTER; SORT_COLUMNS; COMPARE_REF_TO_DBSNP_CHRPOS; 
			GENCODE_ANNOT; GET_FDRS; JOIN_MULTI_COLS; RUN_AWK_SCRIPT;  
			FILTER_BY_FDR; FINAL_SORT; ZIP_AND_TABIX} from './modules/hipfg_nf/hipfgnf/run_processes'

include { HIPFG_NF; WRITE_AWK_NF; SELECT_SCRIPTS } from './modules/hipfg_nf/hipfgnf/setup_processes'


workflow {
	// Intake mdt file
	input_ch = channel.fromPath("00_input/mdt_modified.tsv")
		.splitCsv(header:true, sep:"\t")
		.map { row -> tuple(row.fileid,row.cell_type,row.biosample_type,file(row.input_file),row.output_directory,row.temp_directory,file(row.init_config),file(row.file_config))}
	// input_ch.view()
	
	// Generate Processing Order/Plans
	HIPFG_NF(input_ch)

	WRITE_AWK_NF(HIPFG_NF.out)
	WRITE_AWK_NF.out.view()

	SELECT_SCRIPTS(WRITE_AWK_NF.out)
	// SELECT_SCRIPTS.out.view()

	/*

	// will have to join with select scripts every time
	// look for a better way

	// Task Run, actual processing
	// Re-intake input file and join with task order
	run_ch = channel.fromPath("00_input/mdt_modified.tsv")
		.splitCsv(header:true, sep:"\t")
		.map { row -> tuple(row.fileid,file(row.input_file)) }
		.join(SELECT_SCRIPTS.out)
    
	run_ch.view()
	UNZIP_INPUT(run_ch)
	UNZIP_INPUT.out.view()

	SPLITTER(UNZIP_INPUT.out.join(SELECT_SCRIPTS.out))
	SPLITTER.out.view()

	SORT_COLUMNS(SPLITTER.out.join(SELECT_SCRIPTS.out))
	SORT_COLUMNS.out.view()

	COMPARE_REF_TO_DBSNP_CHRPOS(SORT_COLUMNS.out.join(SELECT_SCRIPTS.out))
	COMPARE_REF_TO_DBSNP_CHRPOS.out.view()

	GENCODE_ANNOT(COMPARE_REF_TO_DBSNP_CHRPOS.out.join(SELECT_SCRIPTS.out))
	GET_FDRS(COMPARE_REF_TO_DBSNP_CHRPOS.out.join(SELECT_SCRIPTS.out))
	
	// join output to feed into join_multi_cols
	join_files = COMPARE_REF_TO_DBSNP_CHRPOS.out.join(GENCODE_ANNOT.out).join(GET_FDRS.out)
	join_files.view()
	JOIN_MULTI_COLS(join_files)

	// awk script is generated in pre-run, look to merging later
	RUN_AWK_SCRIPT(JOIN_MULTI_COLS.out)
	// RUN_AWK_SCRIPT.out.view()

	FILTER_BY_FDR(RUN_AWK_SCRIPT.out.join(SELECT_SCRIPTS.out))

	// join for tabix and zipping all and split columns 
	// replaced in-process, not necessary anymore
	// join_all_signif_files = RUN_AWK_SCRIPT.out.join(FILTER_BY_FDR.out)
	// join_all_signif_files.view()

	FINAL_SORT(FILTER_BY_FDR.out)
	ZIP_AND_TABIX(FINAL_SORT.out)
	// ZIP_AND_TABIX.out.view()
	*/
}