/*
 	* Module: hipfg_nf/hipfgnf
	Subworkflow for utilization based on decision trees
*/

// import processes
/*
 * Pipeline parameters
*/
include { UNZIP_INPUT; SPLITTER; SORT_COLUMNS; 
			COMPARE_REF_TO_DBSNP_CHRPOS; EVALUATE_LINES;
			GENCODE_ANNOT; GET_FDRS; JOIN_MULTI_COLS; 
			COMPLETE_INTERACT; REFORMAT_INTERACTIONS
			RUN_AWK_SCRIPT; FINAL_SORT; GZIP_FINAL; FILTER_BY_FDR; TABIX_ON_ZIPPED
		} from './run_processes'

/* 
* helper function to resolve absolute vs relative paths
* assumes pathing is routing to MDT-CONTAINING DIRECTORY
*/
def resolvePath(String p) {
    (new File(p).isAbsolute() || p.contains('://')) ? file(p) : file("${params.mdt}").parent.resolve(p)
}
/*
* helper function to resolve if a specific process should be completed
*/
def check_process_required(config_path, String key) {
    def prefix = key + "_script_required" + '='
    def line = config_path.readLines().find { line -> line.startsWith(prefix) }
    if (line == null) return null
    return line.substring(prefix.length()).replaceAll('^"|"$', '')
}

def branch_for_step(input_ch, step_name) {
    return input_ch.branch { _fileid, _input_file, file_config, _log ->
        required: check_process_required(file_config, step_name) == "1"
        other: true
    }
}

workflow QTL_WORKFLOW {
	// Generate Processing Order/Plans
	take:
	config_generation_channel
	
	main:
	run_ch=config_generation_channel.map {
			fileid, input_file, file_config, _awk -> 
			tuple(fileid,input_file,file_config)
		}

	UNZIP_INPUT(run_ch)
	
	//** SPLITTER BRANCHING
	check_processes_splitter = UNZIP_INPUT.out
		.branch{ _fileid, _input_file, file_config, _log ->
			required: check_process_required(file_config,"better_splitter") == "1"
			other: true
		}
	SPLITTER(check_processes_splitter.required)
	splitter_channel = check_processes_splitter.other.mix(SPLITTER.out)
	
	// // Sort columns - always occurs
	SORT_COLUMNS(splitter_channel)

	//** DBSNP BRANCHING - always true for qtl and gwas
	check_processes_dbsnp = branch_for_step(SORT_COLUMNS.out, "compare_ref_to_dbSNP_chrPos")
	COMPARE_REF_TO_DBSNP_CHRPOS(check_processes_dbsnp.required)
	EVALUATE_LINES(COMPARE_REF_TO_DBSNP_CHRPOS.out)
	dbsnp_channel = check_processes_dbsnp.other.mix(EVALUATE_LINES.out)

	//** GENCODE ANNOT BRANCHING
	check_processes_gencode = branch_for_step(dbsnp_channel, "gencode_annot")
	GENCODE_ANNOT(check_processes_gencode.required)
	gencode_channel = check_processes_gencode.other.mix(GENCODE_ANNOT.out)

	//** GET_FDR BRANCHING
	check_processes_getfdr = branch_for_step(dbsnp_channel, "get_FDRs")
	GET_FDRS(check_processes_getfdr.required)
	fdrs_channel = check_processes_getfdr.other.mix(GET_FDRS.out)

	// //** JOIN MULTI COLS HANDLING
	join_channel=dbsnp_channel
	.join(fdrs_channel
	.join(gencode_channel
	))
		// get unique files, nest them, and pass into next step
	.map{ cols -> 
		def tag = cols[0]
		def groups = cols[1..-1].collate(3)

		def files = groups.collect { group -> group[0] }.unique()
		def file_config = groups[0][1]
		def logs = groups.collect {group -> group[2] }.unique()
		tuple(tag, files, file_config, logs)
	}

	// // At long last, call the join process
	JOIN_MULTI_COLS(join_channel)

	// // AWK script
	awk_channel = JOIN_MULTI_COLS.out
	.join(
	config_generation_channel.map{
		fileid, _input_file, _file_config, awk -> 
			tuple(fileid, awk)
	}
	)

	RUN_AWK_SCRIPT(awk_channel)

	check_processes_filterbyfdr = branch_for_step(RUN_AWK_SCRIPT.out, "filter_by_fdr")
	FILTER_BY_FDR(check_processes_filterbyfdr.required)
	
	filter_outs_by_signif_level = FILTER_BY_FDR.out.flatMap { fileid, files, file_config, log ->
    	files.collect { file ->
        tuple(fileid, file, file_config, log)
    }
	}
	
	filtered_channel = check_processes_filterbyfdr.other.mix(filter_outs_by_signif_level)

	// //// sort BED-like outputs TODO: add skip for GWAS data
	FINAL_SORT(filtered_channel)

	GZIP_FINAL(FINAL_SORT.out)

	TABIX_ON_ZIPPED(GZIP_FINAL.out)
	// // note to self: use transpose, collect later when splitting and remerging files

	emit:
	GZIP_FINAL.out.mix(TABIX_ON_ZIPPED.out)
}

workflow GWAS_WORKFLOW {
	// Generate Processing Order/Plans
	take:
	config_generation_channel
	
	main:
	run_ch=config_generation_channel.map {
			fileid, input_file, file_config, _awk -> 
			tuple(fileid,input_file,file_config)
		}

	UNZIP_INPUT(run_ch)
	
	//** SPLITTER BRANCHING
	check_processes_splitter = UNZIP_INPUT.out
		.branch{ _fileid, _input_file, file_config, _log ->
			required: check_process_required(file_config,"better_splitter") == "1"
			other: true
		}
	SPLITTER(check_processes_splitter.required)
	splitter_channel = check_processes_splitter.other.mix(SPLITTER.out)
	
	// // Sort columns - always occurs
	SORT_COLUMNS(splitter_channel)

	COMPARE_REF_TO_DBSNP_CHRPOS(SORT_COLUMNS.out)
	EVALUATE_LINES(COMPARE_REF_TO_DBSNP_CHRPOS.out)

	// // AWK script
	awk_channel = EVALUATE_LINES.out
	.join(
	config_generation_channel.map{
		fileid, _input_file, _file_config, awk -> 
			tuple(fileid, awk)
	}
	)

	RUN_AWK_SCRIPT(awk_channel)

	check_processes_filterbyfdr = branch_for_step(RUN_AWK_SCRIPT.out, "filter_by_fdr")
	FILTER_BY_FDR(check_processes_filterbyfdr.required)
	
	filter_outs_by_signif_level = FILTER_BY_FDR.out.flatMap { fileid, files, file_config, log ->
    	files.collect { file ->
        tuple(fileid, file, file_config, log)
    }
	}
	
	filtered_channel = check_processes_filterbyfdr.other.mix(filter_outs_by_signif_level)

	// //// sort BED-like outputs TODO: add skip for GWAS data
	FINAL_SORT(filtered_channel)

	GZIP_FINAL(FINAL_SORT.out)

	// // note to self: use transpose, collect later when splitting and remerging files

	emit:
	GZIP_FINAL.out.mix(GZIP_FINAL.out)
}

workflow CHROMATIN_LOOPS_WORKFLOW {
		take:
	config_generation_channel
	
	main:
	run_ch=config_generation_channel.map {
			fileid, input_file, file_config, _awk -> 
			tuple(fileid,input_file,file_config)
		}

	UNZIP_INPUT(run_ch)
	
	//** SPLITTER BRANCHING
	check_processes_splitter = UNZIP_INPUT.out
		.branch{ _fileid, _input_file, file_config, _log ->
			required: check_process_required(file_config,"better_splitter") == "1"
			other: true
		}
	SPLITTER(check_processes_splitter.required)
	splitter_channel = check_processes_splitter.other.mix(SPLITTER.out)

	COMPLETE_INTERACT(splitter_channel)

	awk_channel = COMPLETE_INTERACT.out
	.join(
	config_generation_channel.map{
		fileid, _input_file, _file_config, awk -> 
			tuple(fileid, awk)
	}
	)

	RUN_AWK_SCRIPT(awk_channel)

	REFORMAT_INTERACTIONS(RUN_AWK_SCRIPT.out)

	FINAL_SORT(REFORMAT_INTERACTIONS.out)

	GZIP_FINAL(FINAL_SORT.out)

	TABIX_ON_ZIPPED(GZIP_FINAL.out)

	emit:
	GZIP_FINAL.out.mix(TABIX_ON_ZIPPED.out)
}


workflow INTERVALS_WORKFLOW {
	// Generate Processing Order/Plans
	take:
	config_generation_channel
	
	main:
	run_ch=config_generation_channel.map {
			fileid, input_file, file_config, _awk -> 
			tuple(fileid,input_file,file_config)
		}

	UNZIP_INPUT(run_ch)
	
	//** SPLITTER BRANCHING
	check_processes_splitter = UNZIP_INPUT.out
		.branch{ _fileid, _input_file, file_config, _log ->
			required: check_process_required(file_config,"better_splitter") == "1"
			other: true
		}
	SPLITTER(check_processes_splitter.required)
	splitter_channel = check_processes_splitter.other.mix(SPLITTER.out)
	
	// // AWK script
	awk_channel = splitter_channel
	.join(
	config_generation_channel.map{
		fileid, _input_file, _file_config, awk -> 
			tuple(fileid, awk)
	}
	)

	RUN_AWK_SCRIPT(awk_channel)

	FINAL_SORT(RUN_AWK_SCRIPT.out)

	GZIP_FINAL(FINAL_SORT.out)

	emit:
	GZIP_FINAL.out.mix(GZIP_FINAL.out)
}

