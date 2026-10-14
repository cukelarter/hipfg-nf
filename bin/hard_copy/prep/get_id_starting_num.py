#!/usr/bin/env python3
import logging
import os
import sys

logger = logging.getLogger(__name__)

def get_id_starting_num(mdt_path, sample_line, my_date):
    """
    Search all run logs in all temp directories for flags indicating the same ID prefix is used.
    Pull the one with the highest ID number.
    """

    ## first acquire all log files in all mentioned temp directories
    temp_dirs=set()
    with open(mdt_path, "r") as f:
        line = f.readline()
        line_counter=1
        req_and_idx = {"fileid":None,"temp_directory":None, "id_prefix":None}
        while line:
            if line_counter==1:
                for k in req_and_idx:
                    found_idx = [ i for i,val in enumerate(line.split("\t")) if val.lower().replace(" ","_").rstrip()==k ]
                    try:
                        req_and_idx[k] = found_idx[0]
                    except IndexError:
                        logger.error(f"{k} not found in MDT! Please provide or use simple_mdt mode.")
                        sys.exit(1)
            else:
                spl_line = line.split("\t")
                temp_dirs.add(spl_line[req_and_idx["temp_directory"]])

            if line_counter == sample_line:
                spl_line = line.split("\t")
                my_id_prefix = spl_line[req_and_idx["id_prefix"]].upper()
                my_fileid = spl_line[req_and_idx["fileid"]]

            line_counter += 1
            line = f.readline()

    log_files=set()
    temp_dirs = list(temp_dirs)
    for tdir in temp_dirs:
        try:
            all_files = os.listdir(os.path.join(tdir, "run_logs"))
        except FileNotFoundError:
            all_files = []
            
        keep_files = [os.path.join(tdir,"run_logs",i) for i in all_files if i[:16] == "hipFG_script_log"]
        log_files.update(set(keep_files))
    
    ## go through these run-log files.
    max_found=0
    signif_factor, var_type_factor = 1,1
    for log_file in list(log_files):
        with open(log_file, "r") as f:
            line = f.readline()
            while line:
                if "hipFG run-date" in line:
                    new_date=line.split("=")[-1].rstrip()
                    if new_date != my_date:
                        break
                if "Splitting by significance" in line:
                    signif_factor=2
                if "Splitting by var-type" in line:
                    var_type_factor=2
                if "FileID" in line:
                    old_fileid = line.split("=")[-1].rstrip()
                    if old_fileid == my_fileid:
                        break

                if ("dataset unique ID" in line) and (my_id_prefix.upper() in line):
                    old_id = line.split("=")[-1].rstrip()
                    try:
                        old_id_int = int(old_id.replace(my_id_prefix, ""))
                    except ValueError:
                        pass
                    old_id_int = old_id_int+(1*var_type_factor*signif_factor)-1
                    max_found = max(max_found, old_id_int)

                line = f.readline()

    return max_found+1
