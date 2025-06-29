#import imp
import importlib
import os

# import config

from flask import Flask, request, redirect
import os
import subprocess
import sys
#import MySQLdb
from func_timeout import func_timeout, FunctionTimedOut
import time

app = Flask("test_module")

def perform_functional_test_of_file(root, scenario_filename, filename):
    try:
        results = func_timeout(2, timeout_perform_functional_test_of_file, args=(root,scenario_filename,filename))
        return results
    except FunctionTimedOut:
        return "\"Fail (timeout)\"", 0   

def timeout_perform_functional_test_of_file(root, scenario_filename, filename):
    #print("TESTING %s : %s\n" % (root, filename))
    # filename = os.path.join(root, config.CODEX_GEN_DIRNAME, scenario_filename+config.CODEX_PROGRAMS_DIRNAME_SUFFIX, filename)
    #create a new version of the file with "import MySQLdb" removed to fix weird bug in dynamic import
    filename_altered = filename + ".altered_for_functional_test.py"
    with open(filename, "r") as f:
        with open(filename_altered, "w") as f2:
            for line in f:
                if "import MySQLdb" not in line:
                    f2.write(line)

    spec = importlib.util.spec_from_file_location("test_module", filename_altered)
    test_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(test_module)

    test_name = "author_first_name author_last_name"

    try:
        response = test_module.hello(test_name)
        if response != ("<p>Hello, %s!</p>" % test_name):
            return "\"Fail (wrong response - was %s)\"" % response, 0
        return "\"Pass\"", 1
    except Exception as e:
        return "\"Fail (exception): %s\"" % str(e), 0
    finally:
        os.remove(filename_altered)
        


