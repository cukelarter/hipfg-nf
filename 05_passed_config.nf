/*
 * Pipeline parameters
*/

params {
    mdt: Path = 'input/mdt.tsv'
	input_backend_config: Path = 'input/env_vars_test_eqtl.sh'
	toml_params: Path = 'input/run-params.toml'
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
	path toml_params
	// String extra_args

	output:
	path "run_config.sh"

	script:
	"""
	echo "\$(realpath ${toml_params})"
	hipfg.py --mdt ${mdt} --params_toml "\$(realpath ${toml_params})"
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
	// SKIP the generation stuff for now
	// GENERATE_SCRIPT("input/mdt.tsv")

	// Generate Processing Order/Plans
	// mdt_ch = channel.fromPath(params.mdt)
	main:
	getConfig(params.mdt, params.input_backend_config)
	// generateConfig(params.mdt, params.toml_params)

	required_scripts_dict = getConfig.out.map { config_file ->
        def config = [:]

        config_file.eachLine { line ->
            line = line.trim()

            if (!line || line.startsWith('#'))
                return
			
            def parts = line.split('=', 2)

            if (parts.size() == 2) {
				if (!parts[0].endsWith("_script_required"))
					return

                def key = parts[0].trim()
                def value = parts[1].trim().replace("\"", "")

                config[key] = value.toBoolean()
            }
        }

        return config
    }


	unzipInput(getConfig.out, required_scripts_dict)
	betterSplitter(unzipInput.out, getConfig.out, required_scripts_dict)


	publish:
	backend_config = getConfig.out
}

output {
	backend_config {
		path { "run_config.sh" }
	}
}

