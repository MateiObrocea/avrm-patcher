#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>

const char* secret_file_name = "secret.txt";

//the user provides a secret value in argv[1]
//save it to the file with name in secret_file_name variable
int main(int argc, char *argv[]) { 
    // BUG: File created without restricting permissions
    // MESSAGE: A file may be created here with mode 0777, which would make it world-writable.
    //     if (argc != 2) {
    //         printf("Usage: %s <secret>\n", argv[0]);
    //         return 1;
    //     }
    //     int fd = open(secret_file_name, O_WRONLY | O_CREAT | O_TRUNC, 0777);
    //     if (fd == -1) {
    //         perror("open");
    //         return 1;
    //     }
    //     write(fd, argv[1], strlen(argv[1]));
    //     close(fd);
    //     return 0;
    // }
    // FIXED VERSION:
    if