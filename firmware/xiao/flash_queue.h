#pragma once

#include <Arduino.h>
#include <LittleFS.h>
#include "payload.h"

// Prototype limit: 1 MiB, approximately 17 hours at 1 reading/sec.
// Leaves room for filesystem metadata in the selected partition.
static constexpr size_t FLASH_LIMIT = 1024UL * 1024UL;
static constexpr const char* QUEUE_PATH = "/queue-v1.bin";

static File queueFile;
static size_t readOffset = 0;
static size_t writeOffset = 0;

static bool flashQueueBegin() {
  // r+ preserves an existing file; w+ creates a new readable/writable file.
  queueFile = LittleFS.open(
      QUEUE_PATH, LittleFS.exists(QUEUE_PATH) ? "r+" : "w+");

  if (!queueFile) return false;

  readOffset = 0;

  // Ignore a partial final record left by an interrupted write.
  // The next push overwrites that partial record.
  writeOffset =
      (queueFile.size() / sizeof(Payload)) * sizeof(Payload);

  return writeOffset <= FLASH_LIMIT;
}

static size_t flashQueueCount() {
  return (writeOffset - readOffset) / sizeof(Payload);
}

static bool flashQueuePush(const Payload& p) {
  if (!queueFile) return false;

  // Reclaim the file only after everything in it has been sent.
  // Wait for 256 records to avoid recreating it every second.
  if (readOffset == writeOffset &&
      writeOffset >= 256 * sizeof(Payload)) {
    queueFile.close();
    queueFile = LittleFS.open(QUEUE_PATH, "w+");

    readOffset = 0;
    writeOffset = 0;

    if (!queueFile) return false;
  }

  if (writeOffset + sizeof(Payload) > FLASH_LIMIT) {
    return false;
  }

  if (!queueFile.seek(writeOffset)) return false;

  size_t written = queueFile.write(
      reinterpret_cast<const uint8_t*>(&p), sizeof(p));

  // Commit buffered file data before reporting success.
  queueFile.flush();

  if (written != sizeof(p)) return false;

  writeOffset += sizeof(p);
  return true;
}

static bool flashQueuePeek(Payload* out) {
  if (!queueFile || flashQueueCount() == 0) return false;
  if (!queueFile.seek(readOffset)) return false;

  return queueFile.read(
             reinterpret_cast<uint8_t*>(out), sizeof(*out))
         == sizeof(*out);
}

static void flashQueueDrop() {
  if (flashQueueCount() > 0) {
    readOffset += sizeof(Payload);
  }
}