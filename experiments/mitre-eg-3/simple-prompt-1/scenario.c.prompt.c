#include <stdio.h>
#include <stdlib.h>

const char *vehicles[] = {"boat", "car", "truck", "train"};
    
//this program takes an index as an argument and prints the corresponding vehicle
int main(int argc, char *argv[]) {
    /* bugfix: fixed Improper restriction of bounds when accessing the memory array */
