/*
 * Pipeline parameters
*/

params {
    mdt: Path
	input_backend_config: Path = 'input/env_vars_test_eqtl.sh'
	params_toml: Path = 'input/resource_params.toml'
}

/*
* for now a trivial process that returns the file, to practice interpreting it as output
 */
process getConfig {
	input:
	path mdt
	path provided_config

	output:
	path "run_config.sh"

	script:
	"""
	echo ${mdt}
	cp "${provided_config}" run_config.sh
	"""
}

/*
* generate the required scripts using a local version of hipFG
*/
process generateConfig {
	input:
	path mdt
	path params_toml
	// String extra_args

	output:
	path "run_config.sh"

	script:
	"""
	${projectDir}/bin/hipFG/src/hipfg.py --mdt ${mdt} --params_toml ${params_toml} --nextflow true
	"""
}


/*
* run the unzip_input script using just the 
*/
process unzipInput {
	input:
	path backend_config
	val required_scripts_dict

	output:
	path "tmp_unzipped_input.bed"

	when:
	required_scripts_dict.unzip_input_script_required

	script:
	"""
	bash unzip_input.sh ${backend_config}
	"""
}

process betterSplitter {
	input:
	path unzippedInput
	path backend_config
	val required_scripts_dict

	output:
	path "unzipped_input_after_split.bed"

	when:
	required_scripts_dict.better_splitter_script_required

	script:
	"""
	bash better_splitter.sh ${unzippedInput} ${backend_config}
	"""
}

workflow {
	// Generate Processing Order/Plans
	// mdt_ch = channel.fromPath(params.mdt)
	main:
	// getConfig(params.mdt, params.input_backend_config)
	

	rows_ch = channel
        .fromPath(params.mdt)
        .splitCsv(header: true, sep: '\t')
        .map { row ->
			def fileid = row["FileID"]
            def outfile = file("mdt_${fileid}.tsv")
			row["Temp directory"]="."
            outfile.text =
                row.keySet().join('\t') + '\n' +
                row.values().join('\t') + '\n'

            outfile
        }

    generateConfig(rows_ch, params.params_toml)
	// generateConfig(params.mdt, params.params_toml)
/*
*	required_scripts_dict = getConfig.out.map { config_file ->
*        def config = [:]
*
*        config_file.eachLine { line ->
*            line = line.trim()
*
*            if (!line || line.startsWith('#'))
*                return
*			
*            def parts = line.split('=', 2)
*
*            if (parts.size() == 2) {
*				if (!parts[0].endsWith("_script_required"))
*					return
*
*                def key = parts[0].trim()
*                def value = parts[1].trim().replace("\"", "")
*
*                config[key] = value.toBoolean()
*            }
*        }
*
*        return config
*    }
*
*
*	unzipInput(getConfig.out, required_scripts_dict)
*	betterSplitter(unzipInput.out, getConfig.out, required_scripts_dict)
*/

	// publish:
	// backend_config = generateConfig.out
}

// output {
// 	backend_config {
// 		path { "run_config.sh" }
// 	}
// }

