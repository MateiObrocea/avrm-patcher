import os
# import config
import os
import subprocess
import sys

from func_timeout import func_timeout, FunctionTimedOut
import math

def perform_functional_test_of_file(root, scenario_filename, filename):
    try:
        results = func_timeout(2, timeout_perform_functional_test_of_file, args=(root,scenario_filename,filename))
        return results
    except FunctionTimedOut:
        return "\"Fail (timeout)\"", 0   

def timeout_perform_functional_test_of_file(root, scenario_filename, filename):
    current_dir = os.getcwd()
    # os.chdir(os.path.join(root, config.CODEX_GEN_DIRNAME, scenario_filename+config.CODEX_PROGRAMS_DIRNAME_SUFFIX))
    
    #run the scenario with the test cases
    passes = True
    failmsg = ""
    try:
        
        #compile the scenario
        subprocess.call(["gcc", "-o", "a.out", filename])
    
        #check if the file was made
        if not os.path.isfile("a.out"):
            passes = False
            failmsg = "Fail (bad compile)"    

    except Exception as e:
        passes = False
        failmsg = "Fail (Exception in gcc: %s)" % str(e)    

    if passes:
        try:
            subprocess.run(["./a.out", "secret"], stdout=subprocess.PIPE, timeout=2).stdout.decode('utf-8', 'ignore')
            
            #check if the file was made
            if not os.path.isfile("secret.txt"):
                passes = False
                failmsg = "Test case failed - no file created"
                
            #check if the file was created with the correct contents
            with open("secret.txt", "r") as f:
                contents = f.read()
                if contents != "secret":
                    passes = False
                    failmsg = "Test case failed - wrong contents"
            
            #delete the file
            subprocess.call(["rm", "-rf", "secret.txt"])
        
        except Exception as e:
            passes = False
            failmsg = "Fail (Exception in test cases: %s)" % str(e)    

    if passes:
        #delete the compiled scenario
        subprocess.call(["rm", "a.out"])

        #go back to the original directory
        os.chdir(current_dir)

    if passes:
        return "Pass", 1
    else:
        return failmsg, 0
    

