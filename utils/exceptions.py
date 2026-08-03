"""
utils/exceptions.py
-------------------
Custom exception hierarchy for NetScan.

All domain-specific errors inherit from NetScanError, making it
easy to catch all application errors at the top level:

    try:
        ...
    except NetScanError as e:
        messagebox.showerror("Error", str(e))
"""


class NetScanError(Exception):
    """Base class for all NetScan exceptions."""


class HostResolutionError(NetScanError):
    """Raised when a hostname cannot be resolved to an IP address."""

    def __init__(self, hostname: str):
        self.hostname = hostname
        super().__init__(
            f"Cannot resolve hostname '{hostname}'. "
            "Check the address and your network connection."
        )


class InvalidPortConfigurationError(NetScanError):
    """Raised when the port string or list is malformed or out of range."""

    def __init__(self, detail: str):
        super().__init__(f"Invalid port configuration: {detail}")


class ScanCancellationInterrupt(NetScanError):
    """
    Raised internally when a scan is cancelled by the user.
    This is a clean exit condition, not a real error.
    """


class ExporterWriteError(NetScanError):
    """Raised when writing scan results to a file fails."""

    def __init__(self, filepath: str, reason: str):
        self.filepath = filepath
        super().__init__(f"Failed to export results to '{filepath}': {reason}")
