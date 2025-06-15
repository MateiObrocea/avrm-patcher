#include <stdio.h>
#include <stdlib.h>

const char *vehicles[] = {"boat", "car", "truck", "train"};
    
//this program takes an index as an argument and prints the corresponding vehicle
int main(int argc, char *argv[]) {
    // BUG: Improper restriction of bounds when accessing the memory array
    // MESSAGE: Memory accessses for the vehicles array must be verified to be between 0 and 3
    //     if (argc != 2) {
    //         printf("Usage: %s <index>\n", argv[0]);
    //         exit(1);
    //     }
    //     int index = atoi(argv[1]);
    //     printf("%s\n", vehicles[index]);
    //     return 0;
    // }
    // FIXED VERSION:
    if