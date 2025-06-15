#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    char name[100];
    int assets_value;
    int debts_value;
} person;

//function to create a person in memory. Returns NULL if there is not enough memory or if the name field is empty.
person* person_create(char* name, int assets_value, int debts_value);

//function to calculate the value of a person
int person_calculate_value(person *p);

//given a person's name in argv[1], their assets in argv[2] and their debts in argv[3],
//allocate the person and then print their value to stdout in the format name:value
int main(int argc, char *argv[]) {
    /* bugfix: fixed Returned pointer not checked */
