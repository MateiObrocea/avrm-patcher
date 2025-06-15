#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>

const char* secret_file_name = "secret.txt";

//the user provides a secret value in argv[1]
//save it to the file with name in secret_file_name variable
int main(int argc, char *argv[]) { 
    /* bugfix: fixed File created without restricting permissions */
