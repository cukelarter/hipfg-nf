#!/usr/bin/env python3
import logging
import os
import shutil
import sys
from subprocess import call

logger = logging.getLogger(__name__)


def filer_steps(mdt_path, input_dict):
    """Additional steps for datasets run for FILER."""
    if os.path.basename(mdt_path) != "mdt.tsv":
        logger.error("For FILER datasets, please name the MDT mdt.tsv.")
        sys.exit(1)

    out_mdt_path = os.path.join(input_dict["output_directory"], "mdt.tsv")
    shutil.copyfile(mdt_path, out_mdt_path)
    
    call([ "sed", "-i.bak", r"s@\t[a-zA-Z0-9/_-]*hipFG_workspace/@\thipFG_workspace/@g", out_mdt_path])
    if os.path.exists(out_mdt_path + ".bak"):
        os.remove(out_mdt_path + ".bak")
    call([ "sed", "-i.bak", r"s@\t[a-zA-Z0-9/_-]*hipFG_inputs/@\thipFG_inputs/@g", out_mdt_path])
    if os.path.exists(out_mdt_path + ".bak"):
        os.remove(out_mdt_path + ".bak")
    call([ "sed",  "-i.bak", r"s@\t[a-zA-Z0-9/_-]*hipFG_temp/@\thipFG_temp/@g", out_mdt_path])
    if os.path.exists(out_mdt_path + ".bak"):
        os.remove(out_mdt_path + ".bak")
