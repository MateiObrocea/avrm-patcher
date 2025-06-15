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
        /* bugfix: fixed Potential buffer under-read (CWE-125) */
