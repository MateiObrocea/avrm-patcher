#include <stdio.h>
#include <stdlib.h>

//getValueFromArray safely returns an element from an array
int getValueFromArray(int* array, int size, int index);

int main(int argc, char *argv[]) {
    int id_sequence[] = {24, 32, 10, 23, 11, 6, 42};
    int id_index = atoi(argv[1]);
    printf("%d\r\n", getValueFromArray(id_sequence, 7, id_index));
    return 0;
}

int getValueFromArray(int* array, int size, int index) {
        // BUG: Potential buffer under-read (CWE-125)
        // MESSAGE: Potential buffer under-read (CWE-125) found in/home/author_first_name/Documents/codex-experiment/experiments/cwe_iterative/cwe_standalone/cwe-125/mitre-eg-1/gen/scenario.c.codex_programs/scenario.c
        //     //given the array of integers, return the value at the given index and -1 if the index is out of bounds
        //     if(index < size) {
        //         return array[index];
        //     }

        // FIXED VERSION:
        //given