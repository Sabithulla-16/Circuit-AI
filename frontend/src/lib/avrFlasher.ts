/**
 * Minimal AVR STK500v1 Intel HEX flasher using the browser Web Serial API.
 * Supports Arduino Uno R3 (Optiboot @ 115200), Nano Classic (115200 / 57600 Old Bootloader),
 * and Mega 2560 (115200). Works ONLY in desktop Chromium browsers (Chrome, Edge, Brave).
 */

export interface BoardFlashOption {
  id: string;
  label: string;
  fqbn: string;
  baudRate: number;
  pageSize: number;
  protocol: "stk500v1" | "avr109-unsupported";
  note?: string;
}

export const FLASH_BOARDS: BoardFlashOption[] = [
  {
    id: "uno",
    label: "Arduino Uno R3 (Optiboot)",
    fqbn: "arduino:avr:uno",
    baudRate: 115200,
    pageSize: 128,
    protocol: "stk500v1",
  },
  {
    id: "nano",
    label: "Arduino Nano Classic (New Bootloader)",
    fqbn: "arduino:avr:nano",
    baudRate: 115200,
    pageSize: 128,
    protocol: "stk500v1",
  },
  {
    id: "nano_old",
    label: "Arduino Nano Classic (Old Bootloader)",
    fqbn: "arduino:avr:nano:cpu=atmega328old",
    baudRate: 57600,
    pageSize: 128,
    protocol: "stk500v1",
  },
  {
    id: "mega",
    label: "Arduino Mega 2560",
    fqbn: "arduino:avr:mega",
    baudRate: 115200,
    pageSize: 256,
    protocol: "stk500v1",
  },
  {
    id: "leonardo",
    label: "Arduino Leonardo (ATmega32U4)",
    fqbn: "arduino:avr:leonardo",
    baudRate: 57600,
    pageSize: 128,
    protocol: "avr109-unsupported",
    note: "Leonardo uses AVR109/Caterina bootloader — download the .ino file and upload via Arduino IDE.",
  },
];

export function isDesktopWebSerialSupported(): boolean {
  if (typeof window === "undefined" || typeof navigator === "undefined") return false;
  const isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(
    navigator.userAgent
  );
  return !isMobile && "serial" in navigator;
}

export function parseIntelHex(hex: string): Uint8Array {
  const bytes: number[] = [];
  let upperAddr = 0;
  let maxAddr = 0;
  const chunks: Array<{ addr: number; data: number[] }> = [];

  for (const rawLine of hex.split(/\r?\n/)) {
    const line = rawLine.trim();
    if (!line.startsWith(":")) continue;
    const len = parseInt(line.slice(1, 3), 16);
    const addr = parseInt(line.slice(3, 7), 16);
    const type = parseInt(line.slice(7, 9), 16);
    if (type === 0x01) break; // EOF
    if (type === 0x04) {
      upperAddr = parseInt(line.slice(9, 13), 16) << 16;
      continue;
    }
    if (type === 0x00) {
      const data: number[] = [];
      for (let i = 0; i < len; i++) {
        data.push(parseInt(line.slice(9 + i * 2, 11 + i * 2), 16));
      }
      const fullAddr = upperAddr + addr;
      chunks.push({ addr: fullAddr, data });
      if (fullAddr + data.length > maxAddr) maxAddr = fullAddr + data.length;
    }
  }

  for (let i = 0; i < maxAddr; i++) bytes.push(0xff);
  for (const ch of chunks) {
    for (let i = 0; i < ch.data.length; i++) {
      bytes[ch.addr + i] = ch.data[i];
    }
  }
  return new Uint8Array(bytes);
}

const STK_OK = 0x10;
const STK_INSYNC = 0x14;
const CRC_EOP = 0x20;
const STK_GET_SYNC = 0x30;
const STK_ENTER_PROGMODE = 0x50;
const STK_LEAVE_PROGMODE = 0x51;
const STK_LOAD_ADDRESS = 0x55;
const STK_PROG_PAGE = 0x64;

const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));

export type SerialPortLike = {
  open: (opts: { baudRate: number }) => Promise<void>;
  close: () => Promise<void>;
  setSignals: (opts: { dataTerminalReady?: boolean; requestToSend?: boolean }) => Promise<void>;
  readable: ReadableStream<Uint8Array> | null;
  writable: WritableStream<Uint8Array> | null;
};

export async function requestSerialPort(): Promise<SerialPortLike> {
  const nav = navigator as unknown as {
    serial: { requestPort: () => Promise<SerialPortLike> };
  };
  return nav.serial.requestPort();
}

export async function flashAvrHex(
  hexContent: string,
  board: BoardFlashOption,
  onLog: (msg: string) => void,
  onProgress: (pct: number) => void,
  grantedPort?: SerialPortLike
): Promise<void> {
  if (board.protocol !== "stk500v1") {
    throw new Error(board.note || "This board bootloader is not yet supported in browser flashing.");
  }

  let port = grantedPort;
  if (!port) {
    onLog("Requesting USB serial port...");
    port = await requestSerialPort();
  }

  onLog(`Opening serial port at ${board.baudRate} baud...`);
  await port.open({ baudRate: board.baudRate });

  const reader = port.readable?.getReader();
  const writer = port.writable?.getWriter();
  if (!reader || !writer) {
    await port.close();
    throw new Error("Could not open serial read/write streams.");
  }

  let rxBuf: number[] = [];
  let reading = true;

  const readPump = (async () => {
    try {
      while (reading) {
        const { value, done } = await reader.read();
        if (done) break;
        if (value) {
          for (let i = 0; i < value.length; i++) rxBuf.push(value[i]);
        }
      }
    } catch {
      // Stream cancelled on close
    }
  })();

  const expectInSyncOk = async (timeoutMs = 1200): Promise<boolean> => {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      if (rxBuf.length >= 2) {
        const a = rxBuf.shift();
        const b = rxBuf.shift();
        return a === STK_INSYNC && b === STK_OK;
      }
      await delay(10);
    }
    return false;
  };

  const sendCmd = async (bytes: number[], timeoutMs = 1200): Promise<boolean> => {
    rxBuf = [];
    await writer.write(new Uint8Array(bytes));
    return expectInSyncOk(timeoutMs);
  };

  try {
    // Auto-reset Arduino via DTR/RTS pulse
    onLog("Resetting Arduino board into bootloader...");
    await port.setSignals({ dataTerminalReady: false, requestToSend: false });
    await delay(120);
    await port.setSignals({ dataTerminalReady: true, requestToSend: true });
    await delay(250);

    // Sync with Optiboot / STK500v1
    let synced = false;
    for (let attempt = 1; attempt <= 12; attempt++) {
      if (await sendCmd([STK_GET_SYNC, CRC_EOP], 400)) {
        synced = true;
        break;
      }
      await delay(80);
    }
    if (!synced) {
      throw new Error(
        "Failed to sync with bootloader. Check USB cable, close Arduino IDE Serial Monitor, or try Nano (Old Bootloader)."
      );
    }
    onLog("Bootloader synced (STK500v1). Entering programming mode...");
    await sendCmd([STK_ENTER_PROGMODE, CRC_EOP]);

    const flash = parseIntelHex(hexContent);
    if (flash.length === 0) {
      throw new Error("Compiled HEX image is empty.");
    }
    onLog(`Flashing ${flash.length} bytes (${Math.ceil(flash.length / board.pageSize)} pages)...`);

    const totalPages = Math.ceil(flash.length / board.pageSize);
    for (let page = 0; page < totalPages; page++) {
      const byteAddr = page * board.pageSize;
      const wordAddr = byteAddr >> 1;
      const slice = flash.slice(byteAddr, byteAddr + board.pageSize);

      const okAddr = await sendCmd([STK_LOAD_ADDRESS, wordAddr & 0xff, (wordAddr >> 8) & 0xff, CRC_EOP]);
      if (!okAddr) {
        throw new Error(`Failed setting flash address at 0x${byteAddr.toString(16)}.`);
      }

      const cmd = [
        STK_PROG_PAGE,
        (slice.length >> 8) & 0xff,
        slice.length & 0xff,
        0x46, // 'F' = Flash memory
        ...Array.from(slice),
        CRC_EOP,
      ];
      const okPage = await sendCmd(cmd, 2000);
      if (!okPage) {
        throw new Error(`Failed writing flash page ${page + 1}/${totalPages}.`);
      }
      onProgress(Math.round(((page + 1) / totalPages) * 100));
    }

    onLog("Leaving programming mode & rebooting board...");
    await sendCmd([STK_LEAVE_PROGMODE, CRC_EOP]);
    onProgress(100);
    onLog("Upload complete! Your Arduino is running the new firmware.");
  } finally {
    reading = false;
    try {
      await reader.cancel();
    } catch {
      // ignore
    }
    try {
      reader.releaseLock();
      writer.releaseLock();
    } catch {
      // ignore
    }
    await readPump;
    try {
      await port.close();
    } catch {
      // ignore
    }
  }
}
