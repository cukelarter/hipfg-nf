/*
 * Pipeline parameters
*/
include { UNZIP_INPUT; SPLITTER; SORT_COLUMNS; 
			COMPARE_REF_TO_DBSNP_CHRPOS; EVALUATE_LINES;
			GENCODE_ANNOT; GET_FDRS; JOIN_MULTI_COLS; 
			RUN_AWK_SCRIPT; FINAL_SORT; GZIP_FINAL; FILTER_BY_FDR; TABIX_ON_ZIPPED
		} from './modules/hipfg_nf/hipfgnf/run_processes'

include { GENERATE_SCRIPTS } from './modules/hipfg_nf/hipfgnf/setup_processes'

params {
    mdt: Path = './input/mdt_luke_local.tsv' // temporary default
	params_toml: Path = './input/resource-params_luke.toml'
}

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

workflow {
	// Generate Processing Order/Plans
	main:

	// Alternative: build a "channel" that is really just channeling the row index to be read by generate_scripts
	def n_samples=params.mdt.countLines()
	rows_ch = channel
		.fromPath(file(params.mdt))
		.splitCsv(header: true, sep: '\t')
		.map { row -> tuple(
			"${row.FileID}",
			file(resolvePath("${row.'Input file'}")), 
			file(resolvePath("${row.'File config'}")), 
			file(params.mdt), 
			file(params.params_toml)) 
		}
		.merge( channel.of(2..n_samples) )

	GENERATE_SCRIPTS(rows_ch)
	// output: [tag, infile, run_config, awk]

	// DROP awk for now, and add back later when required
	run_ch=GENERATE_SCRIPTS.out
		.map {
			fileid, input_file, file_config, _awk -> 
			tuple(fileid,input_file,file_config)
		}

	// ***TODO: find better way to accomplish branching, somehow
	UNZIP_INPUT(run_ch)

	//** SPLITTER BRANCHING
	check_processes_splitter = UNZIP_INPUT.out
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"better_splitter") == "1"
			other: true
		}
	SPLITTER(check_processes_splitter.required)
	splitter_channel = check_processes_splitter.other.mix(SPLITTER.out)
	
	// Sort columns - always occurs
	SORT_COLUMNS(splitter_channel)

	//** DBSNP BRANCHING - always true for qtl and gwas
	check_processes_dbsnp = SORT_COLUMNS.out
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"compare_ref_to_dbSNP_chrPos") == "1"
			other: true
		}
	COMPARE_REF_TO_DBSNP_CHRPOS(check_processes_dbsnp.required)
	EVALUATE_LINES(COMPARE_REF_TO_DBSNP_CHRPOS.out)
	dbsnp_channel = check_processes_dbsnp.other.mix(EVALUATE_LINES.out)
	// dbsnp_channel.view()

	//** GENCODE ANNOT BRANCHING
	check_processes_gencode = dbsnp_channel
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"gencode_annot") == "1"
			other: true
		}
	GENCODE_ANNOT(check_processes_gencode.required)
	gencode_channel = check_processes_gencode.other.mix(GENCODE_ANNOT.out)
	// gencode_channel.view()	

	//** GET_FDR BRANCHING
	check_processes_getfdr = dbsnp_channel
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"get_FDRs") == "1"
			other: true
		}
	GET_FDRS(check_processes_getfdr.required)
	fdrs_channel = check_processes_getfdr.other.mix(GET_FDRS.out)
	// fdrs_channel.view()	

	//** JOIN MULTI COLS HANDLING
	// Idea 1: Pass null file values and hope for the best - not a good idea, apparently!
	// Idea 2: Change function to accept any number of input paths, for staging, and let config handle the specificity
	// Idea 3: Delete config emissions, reorder to prepare for awk call

	// Max width of multi-col join: 3
		// join 3 split channels    // emit first tuple entries, tag and data file
	join_channel=dbsnp_channel   .map{ tuple -> tuple[0..1] }
	.join(fdrs_channel           .map{ tuple -> tuple[0..1] }
	.join(gencode_channel        .map{ tuple -> tuple[0..1] }
	))
		// get unique files, nest them, and pass into next step
	.map{ cols -> 
		def tag = cols[0]
		// def config = cols[2]
		def files = cols[1..-1]
			.unique()
		tuple(tag, files)
	}
		// join with original config
	join_channel=GENERATE_SCRIPTS.out.map{
		fileid, _input_file, file_config, _awk -> 
			tuple(fileid,file_config)
	}
	.join(join_channel)
	// At long last, call the join process
	JOIN_MULTI_COLS(join_channel)

	// AWK script
	awk_channel = JOIN_MULTI_COLS.out
	.join(
	GENERATE_SCRIPTS.out.map{
		fileid, _input_file, _file_config, awk -> 
			tuple(fileid, awk)
	}
	)
	RUN_AWK_SCRIPT(awk_channel)

	//// FILTER BY FDR
	// use channels to save whether process needs to run. Have to use gen_scripts output to fetch the run_config
	check_processes_filterbyfdr = RUN_AWK_SCRIPT.out
	.join(
			GENERATE_SCRIPTS.out.map{
				fileid, _input_file, file_config, _awk -> 
			tuple(fileid, file_config)
	})
	.branch{ _fileid, _formatted_output, file_config ->
		required: check_process_required(file_config,"filter_by_fdr") == "1"
		other: true
	}

	FILTER_BY_FDR(check_processes_filterbyfdr.required)
	
	filtered_out = FILTER_BY_FDR.out
		.join(
			GENERATE_SCRIPTS.out.map{
				fileid, _input_file, file_config, _awk -> 
			tuple(fileid, file_config)
	})

	filtered_channel = check_processes_filterbyfdr.other.mix(filtered_out)

	//// sort BED-like outputs TODO: add skip for GWAS data
	FINAL_SORT(filtered_channel)

	// // assemble the channel for gzip
	zip_channel = GENERATE_SCRIPTS.out.map{
		fileid, _input_file, file_config, _awk -> 
			tuple(fileid,file_config)
	}
	.join(FINAL_SORT.out)
	.map {
			fileid, file_config, formatted_file -> 
			tuple(fileid, formatted_file, file_config)
		}

	// zip_channel.view()

	GZIP_FINAL(zip_channel)

	tabix_channel = GENERATE_SCRIPTS.out.map{
		fileid, _input_file, file_config, _awk -> 
			tuple(fileid,file_config)
	}
	.join(GZIP_FINAL.out)
	.map {
			fileid, file_config, formatted_file -> 
			tuple(fileid, formatted_file, file_config)
		}

	TABIX_ON_ZIPPED(tabix_channel)
	// note to self: use transpose, collect later when splitting and remerging files
}

