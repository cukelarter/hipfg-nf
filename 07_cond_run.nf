/*
 * Pipeline parameters
*/
include { UNZIP_INPUT; SPLITTER; SORT_COLUMNS; 
			COMPARE_REF_TO_DBSNP_CHRPOS; EVALUATE_LINES;
			GENCODE_ANNOT; GET_FDRS 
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
// def shouldIRunThisProcess(File config, String process_name)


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
	rows_ch.view()

	GENERATE_SCRIPTS(rows_ch)
	// output: [tag, infile, run_config, awk]
	// DROP awk for now, and add back later when required
	run_ch=GENERATE_SCRIPTS.out
		.map {
			fileid, input_file, file_config, _awk -> 
			tuple(fileid,input_file,file_config)
		}
	run_ch.view()

	// ***TODO: find better way to accomplish branching, somehow
	UNZIP_INPUT(run_ch)
	// UNZIP_INPUT.out.view()

	//** SPLITTER BRANCHING
	check_processes_splitter = UNZIP_INPUT.out
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"better_splitter") == "1"
			other: true
		}
	SPLITTER(check_processes_splitter.required)
	mixed_inputs = check_processes_splitter.other.mix(SPLITTER.out)
	// SPLITTER(UNZIP_INPUT.out)
	// SPLITTER.out.view()
	
	SORT_COLUMNS(mixed_inputs)
	// SORT_COLUMNS.out.view()

	//** DBSNP BRANCHING - always true for qtl and gwas
	check_processes_dbsnp = SORT_COLUMNS.out
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"compare_ref_to_dbSNP_chrPos") == "1"
			other: true
		}
	COMPARE_REF_TO_DBSNP_CHRPOS(check_processes_dbsnp.required)
	EVALUATE_LINES(COMPARE_REF_TO_DBSNP_CHRPOS.out)
	mixed_inputs = check_processes_dbsnp.other.mix(EVALUATE_LINES.out)
	mixed_inputs.view()

	//** GENCODE ANNOT BRANCHING
	check_processes_gencode = mixed_inputs
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"gencode_annot") == "1"
			other: true
		}
	GENCODE_ANNOT(check_processes_gencode.required)
	gencode_channel = check_processes_gencode.other.mix(GENCODE_ANNOT.out)
	gencode_channel.view()	

	//** GET_FDR BRANCHING
	check_processes_getfdr = mixed_inputs
		.branch{ _fileid, _input_file, file_config ->
			required: check_process_required(file_config,"get_FDRs") == "1"
			other: true
		}
	// GET_FDRS(check_processes_getfdr.required)
	// fdrs_channel = check_processes_getfdr.other.mix(GET_FDRS.out)
	// fdrs_channel.view()	

	//** JOIN MULTI COLS HANDLING
	// Attempt 1: Pass null file values and hope for the best

}

