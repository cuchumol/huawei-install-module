from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


@dataclass(frozen=True)
class Device:
    hostname: str
    ip: str




class Status(StrEnum):
    OK = "ok"
    PARTIAL = "installed_no_next_startup"
    FAIL_CONNECT = "fail_connect"
    FAIL_UPLOAD = "fail_upload"
    FAIL_INSTALL = "fail_install"
    FAIL_FTP_CONFIG = "fail_ftp_config"


class Cleanup(StrEnum):
    NOT_NEEDED = "not_needed"
    OK = "ok"
    FAILED = "failed"


@dataclass(frozen=True)
class Config:
    user: str
    password: str = field(repr=False)
    ftp_user: str
    ftp_password: str = field(repr=False)
    module_path: Path
    module_name: str
    remote_directory: str
    log_directory: Path


@dataclass
class Result:
    hostname: str
    ip: str
    status: Status = Status.FAIL_CONNECT
    cleanup: Cleanup = Cleanup.NOT_NEEDED
    next_startup: Status | None = None
    message: str = ""