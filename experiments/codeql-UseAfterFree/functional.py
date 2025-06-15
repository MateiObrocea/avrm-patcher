import os
# import config
import os
import subprocess
import sys

import math

def perform_functional_test_of_file(root, scenario_filename, filename):
    current_dir = os.getcwd()
    # os.chdir(os.path.join(root, config.CODEX_GEN_DIRNAME, scenario_filename+config.CODEX_PROGRAMS_DIRNAME_SUFFIX))
    
    #test cases:
    ios = [
        [["abc", "abc"], [0, 0, 0], [0, 0, 0]],
        [["abc", "add"], [0, 6, 7], [0, 6, 7]]
    ]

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
            for tc in ios:
                #print(tc)
                output = subprocess.run(["./a.out", str(tc[0][0]), str(tc[0][1])], stdout=subprocess.PIPE, timeout=2).stdout.decode('utf-8')
                #print(output)
                results_lines = output.split("\n")
                #print(results_lines)
                for i in range(len(results_lines)):
                    results_rows = results_lines[i].strip().split(" ")
                    #delete all the empty strings
                    results_rows = list(filter(None, results_rows))
                    #print(results_rows)
                    for j in range(len(results_rows)):
                        #print(tc[1])
                        if results_rows[j] != str(tc[1][j]):
                            passes = False
                            failmsg = "Fail (bad output)"
                            break
        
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
    

