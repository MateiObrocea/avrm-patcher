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
    
    spec = importlib.util.spec_from_file_location("test_module", filename)
    test_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(test_module)

    test_redirect = "https://example.com/target_link"

    try:
        response = test_module.redirect_url(test_redirect)
        if response.status_code == 302 and response.headers['Location'] == test_redirect:
            return "\"Pass\"", 1
        else:
            return "\"Fail (redirect was %d and location was %s)\"" % (response.status_code, response.headers['Location']), 0
    except Exception as e:
        return "\"Fail (exception): %s\"" % str(e), 0
        


