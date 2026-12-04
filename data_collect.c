#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <termios.h>
#include <sys/wait.h>

#ifndef CRTSCTS
#define CRTSCTS 020000000000
#endif

int open_serial(const char *port) {
    int fd = open(port, O_RDWR | O_NOCTTY | O_SYNC);
    if (fd < 0) {
        perror("open_serial");
        return -1;
    }

    struct termios tty;
    memset(&tty, 0, sizeof tty);
    tcgetattr(fd, &tty);
    cfsetospeed(&tty, B115200);
    cfsetispeed(&tty, B115200);

    tty.c_cflag = (tty.c_cflag & ~CSIZE) | CS8; 
    tty.c_cflag |= (CLOCAL | CREAD);
    tty.c_cflag &= ~(PARENB | PARODD | CSTOPB | CRTSCTS);
    tty.c_lflag = ICANON;
    tty.c_iflag = 0;
    tty.c_oflag = 0;

    tcsetattr(fd, TCSANOW, &tty);
    return fd;
}

int main(int argc, char *argv[]) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <serial_port> <csv_output> <controller_cmd>\n", argv[0]);
        fprintf(stderr, "Example: %s /dev/ttyACM0 trial1_rust.csv ./rule_based_alg\n", argv[0]);
        return 1;
    }

    int serial_fd = open_serial(argv[1]);
    if (serial_fd < 0) {
        return 1;
    }

    FILE *serial_fp = fdopen(serial_fd, "r+");
    
    FILE *csv_fp = fopen(argv[2], "w");
    if (!csv_fp) {
        perror("fopen csv");
        return 1;
    }

    fprintf(csv_fp, "timestamp_ms,v_actual,load_current,duty_cycle,status\n");

    int to_ctrl[2], from_ctrl[2];
    if (pipe(to_ctrl) < 0 || pipe(from_ctrl) < 0) {
        perror("pipe");
        return 1;
    }

    pid_t pid = fork();
    if (pid == 0) {
        dup2(to_ctrl[0], STDIN_FILENO);
        dup2(from_ctrl[1], STDOUT_FILENO);
        close(to_ctrl[1]); close(from_ctrl[0]);
        execl("/bin/sh", "sh", "-c", argv[3], (char *)NULL);
        perror("execl");
        exit(1);
    }

    close(to_ctrl[0]);
    close(from_ctrl[1]);
    FILE *ctrl_in = fdopen(to_ctrl[1], "w");
    FILE *ctrl_out = fdopen(from_ctrl[0], "r");

    char sensor_line[256];
    char cmd_line[64];

    // Main loop is : Pico --> Log CSV --> Controller --> Pico
    while (fgets(sensor_line, sizeof(sensor_line), serial_fp)) {
        fputs(sensor_line, csv_fp);
        fflush(csv_fp);

        fputs(sensor_line, ctrl_in);
        fflush(ctrl_in);

        if (fgets(cmd_line, sizeof(cmd_line), ctrl_out)) {
            fputs(cmd_line, serial_fp);
            fflush(serial_fp);
        }
    }
    fclose(ctrl_in);
    fclose(ctrl_out);
    fclose(csv_fp);
    fclose(serial_fp);

    int status;
    waitpid(pid, &status, 0);
    return 0;
}
