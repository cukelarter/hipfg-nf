#!/usr/bin/env python3
## TODO: slated for removal
import logging
import os

logger = logging.getLogger(__name__)  

def move_old_logs(input_df):
    """
    Move the old samplelog, awk script, and autopipeline when a new run is started. 
    """
    new_auto_pipeline=os.path.join(input_df["temp_directory"], "auto_pipeline_{}.sh".format(input_df["fileid"]))
    with open(new_auto_pipeline, "r") as f:
        try:
            date_line = next( i for i in f if "my_date=" in i )
            new_dl = date_line.rstrip().split("=")[1].replace("\"", "")
            new_dl = "v"+new_dl.replace(" ","_").replace(":","-")
        except IndexError:
            logger.warning("Date missing from previous auto-pipeline. Did it fail? Using \"old\" as placeholder date ID.")
            date_line = "old"
            new_dl = "old"
            if os.path.exists(os.path.join(input_df["temp_directory"], "run_logs", new_dl))==False:
                os.mkdir(os.path.join(input_df["temp_directory"], "run_logs", new_dl))

    if os.path.exists(new_auto_pipeline):
        if not os.path.exists(os.path.join(input_df["temp_directory"], "run_logs", new_dl)):
            os.mkdir(os.path.join(input_df["temp_directory"], "run_logs", new_dl))
        os.rename(new_auto_pipeline, os.path.join(input_df["temp_directory"], "run_logs", new_dl, "auto_pipeline_{}.sh".format(input_df["fileid"])))
    
    sample_log_path = os.path.join(input_df["temp_directory"], "sample_logs", "samplelog_{}.txt".format(input_df["fileid"]))
    if os.path.exists(sample_log_path):
        if not os.path.exists(os.path.join(input_df["temp_directory"], "run_logs", new_dl)):
                    os.mkdir(os.path.join(input_df["temp_directory"], "run_logs", new_dl))
        os.rename(sample_log_path, os.path.join(input_df["temp_directory"], "run_logs", new_dl, "samplelog_{}.txt".format(input_df["fileid"])))
