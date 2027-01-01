// SPDX-License-Identifier: Apache-2.0

#include <errno.h>
#include <fcntl.h>
#include <log/log.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

#include <linux/stml0xx.h>

#define FIRMWARE_PATH "/vendor/firmware/sensorhubfw.bin"
#define FLASHED_PATH "/data/vendor/sensorhub/flashed"

#define FLASH_BASE 0x08000000u
#define FLASH_SIZE 0x10000u
#define RAM_BASE 0x20000000u
#define RAM_SIZE 0x2000u
#define PACKET_SIZE 256u

static unsigned char firmware[FLASH_SIZE + PACKET_SIZE];

static bool wait_ready(int fd, int attempts)
{
    while (attempts-- > 0) {
        unsigned char ready = 0;
        if (ioctl(fd, STML0XX_IOCTL_GET_BOOTED, &ready) == 0 && ready) {
            return true;
        }
        usleep(100000);
    }
    return false;
}

static bool start_hub(int fd)
{
    unsigned char unused = 0;
    if (ioctl(fd, STML0XX_IOCTL_NORMALMODE, &unused) < 0) {
        ALOGE("Failed to start the STML0xx sensor hub: %m");
        return false;
    }
    return true;
}

static size_t load_firmware(void)
{
    int fd = open(FIRMWARE_PATH, O_RDONLY | O_CLOEXEC);
    if (fd < 0) {
        ALOGE("Failed to open the STML0xx firmware: %m");
        return 0;
    }

    size_t size = 0;
    while (size < sizeof(firmware)) {
        ssize_t count = TEMP_FAILURE_RETRY(read(fd, firmware + size, sizeof(firmware) - size));
        if (count < 0) {
            ALOGE("Failed to read the STML0xx firmware: %m");
            close(fd);
            return 0;
        }
        if (count == 0) {
            break;
        }
        size += count;
    }
    close(fd);

    uint32_t vectors[2];
    memcpy(vectors, firmware, sizeof(vectors));
    if (size < PACKET_SIZE || size > FLASH_SIZE || vectors[0] <= RAM_BASE ||
        vectors[0] > RAM_BASE + RAM_SIZE || vectors[1] < FLASH_BASE ||
        vectors[1] >= FLASH_BASE + size) {
        ALOGE("Invalid STML0xx firmware");
        return 0;
    }

    return (size + 7) & ~(size_t)7;
}

static bool write_firmware(int fd, size_t size)
{
    unsigned char unused = 0;
    unsigned int address = FLASH_BASE;

    if (ioctl(fd, STML0XX_IOCTL_BOOTLOADERMODE, &unused) < 0) {
        ALOGE("The STML0xx bootloader did not answer: %m");
        return false;
    }
    if (ioctl(fd, STML0XX_IOCTL_MASSERASE, &unused) < 0) {
        ALOGE("Failed to erase the STML0xx sensor hub: %m");
        return false;
    }
    if (ioctl(fd, STML0XX_IOCTL_SETSTARTADDR, &address) < 0) {
        ALOGE("Failed to set the STML0xx flash address: %m");
        return false;
    }

    for (size_t offset = 0; offset < size; offset += PACKET_SIZE) {
        size_t length = size - offset < PACKET_SIZE ? size - offset : PACKET_SIZE;
        if (write(fd, firmware + offset, length) < 0) {
            ALOGE("Failed to write the STML0xx firmware at %zu: %m", offset);
            return false;
        }
    }
    return true;
}

static int recover_hub(int fd)
{
    if (wait_ready(fd, 50)) {
        return 0;
    }

    size_t size = load_firmware();
    if (size == 0) {
        return 1;
    }

    int flashed = open(FLASHED_PATH, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
    if (flashed < 0) {
        ALOGE("Not flashing the STML0xx sensor hub again: %m");
        return 1;
    }
    close(flashed);

    ALOGI("Flashing the STML0xx sensor hub");
    if (!write_firmware(fd, size)) {
        unlink(FLASHED_PATH);
        start_hub(fd);
        return 1;
    }

    if (!start_hub(fd) || !wait_ready(fd, 50)) {
        ALOGE("STML0xx sensor hub did not become ready after flashing");
        return 1;
    }

    ALOGI("STML0xx sensor hub flashed");
    return 0;
}

int main(int argc, char **argv)
{
    int fd = open("/dev/stml0xx", O_RDWR | O_CLOEXEC);
    if (fd < 0) {
        ALOGE("Failed to open the STML0xx sensor hub: %m");
        return 1;
    }

    int ret = 0;
    if (argc > 1 && strcmp(argv[1], "recover") == 0) {
        ret = recover_hub(fd);
    } else if (!start_hub(fd)) {
        ret = 1;
    } else if (!wait_ready(fd, 20)) {
        ALOGE("STML0xx sensor hub did not become ready");
        ret = 1;
    }

    close(fd);
    return ret;
}
