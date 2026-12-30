import usb.backend.libusb1
import usb.core
import usb.util
import logging

from escpos.printer import Usb


PRINTER_VENDOR_ID = 0x0416
PRINTER_PRODUCT_ID = 0x5011
PRINTER_CHAR_WIDTH = 48
PRINTER_WIDTH_PX = 640
PRINTER_DPI = 203  # Usually 203 DPI = 8 dots/mm


_PRINTER = None

logger = logger = logging.getLogger("uvicorn") 
logger.setLevel(logging.INFO)


class PrinterError(Exception):
    pass


def _log(message, verbose):
  _log(message, verbose, level="info")
        
def _log(message, verbose, level="info"):
    if not verbose:
        return

    if level == "info":
        logger.info("prt - " + message)
    elif level == "warning":
        logger.warning("prt - " + message)
    elif level == "error":
        logger.error("prt - " + message)
    else:
        logger.info("prt - " + message)


def find_printer(verbose=True, stream_mode=False, force_refresh=False):
    global _PRINTER

    if force_refresh:
        reset_printer(verbose=verbose)

    if _PRINTER is not None:
        return _PRINTER

    printer = _discover_printer(
        verbose=verbose,
        stream_mode=stream_mode
    )

    try:
        printer._raw(b'\x1b\x40')
        _log("Printer initialized.", verbose)
    except Exception as e:
        try:
            printer.close()
        except Exception:
            pass
        raise PrinterError(
            f"Failed to initialize printer: {e}"
        ) from e

    _PRINTER = printer
    return printer


def _discover_printer(verbose=True, stream_mode=False):
    try:
        printer = Usb(
            PRINTER_VENDOR_ID,
            PRINTER_PRODUCT_ID,
            interface=0
        )

        _log(
            f"Printer opened: "
            f"{hex(PRINTER_VENDOR_ID)}:"
            f"{hex(PRINTER_PRODUCT_ID)}",
            verbose
        )

        return printer

    except usb.core.USBError as e:
        raise PrinterError(
            f"USB connection failed: {e}"
        ) from e
            

def reset_formatting(printer=None):
    if printer is None:
        printer = find_printer()
    init_printer_state(printer)
    

def init_printer_state(printer):
    """
    Full ESC/POS reset + canonical defaults
    """
    printer._raw(b'\x1b\x40')  # ESC @

    # normalize state explicitly
    printer.set(
        align='left',
        bold=False,
        width=1,
        height=1
    )
    # underline off
    send_raw(printer, b'\x1b\x2d\x00')


def send_raw(printer, data: bytes): #BROKEN!
    """
    Send raw ESC/POS bytes to the printer.
    Works with escpos.printer.Usb and other escpos printers.
    """
    # Preferred: use the _raw() method if available (all escpos printers have it)
    if hasattr(printer, "_raw") and callable(printer._raw):
        printer._raw(data)
    else:
        # Fallback for very low-level USB objects
        if not hasattr(printer, "device"):
            raise RuntimeError("Printer object has no _raw method and no device attribute.")
        cfg = printer.device[0]             # first configuration
        intf = cfg[(0, 0)]                  # first interface, alt 0
        ep_out = intf[0]                     # first OUT endpoint
        printer.device.write(ep_out.bEndpointAddress, data)


def reset_printer(verbose=True):
    global _PRINTER

    printer = _PRINTER
    _PRINTER = None

    if printer is not None:
        try:
            printer.close()
            _log("Printer connection closed.", verbose)
        except Exception as e:
            _log(
                f"Error closing printer: {e}",
                verbose,
                level="warning"
            )
    
def cut_paper(verbose=True):
    printer = find_printer(verbose=verbose)
    printer.cut()
    _log("Paper cut completed.", verbose)