"""SSH-Client für den motionEye-Raspberry-Pi.

Benutzt paramiko; alle Funktionen sind synchron und laufen im Ausführungsthread.
"""

import socket

import paramiko
from paramiko.ed25519key import Ed25519Key

# hostname, Modell, Kernel und MAC in einem Aufruf.
# Das Modell endet in device-tree auf ein NUL; echo trennt die Zeile ab.
INFO_COMMAND = (
    "hostname; cat /proc/device-tree/model | tr -d '\\0'; echo; "
    "uname -r; cat /sys/class/net/eth0/address"
)


class MotionEyePiError(Exception):
    """Der Pi ist nicht erreichbar oder ein Befehl schlägt fehl."""


class MotionEyePiAuthError(MotionEyePiError):
    """Der Pi hat die SSH-Anmeldung abgelehnt."""


def _load_key(path: str) -> paramiko.PKey:
    """Private Key aus einer Datei lesen (ed25519, RSA, ECDSA)."""
    for kind in (Ed25519Key, paramiko.RSAKey, paramiko.ECDSAKey):
        try:
            return kind.from_private_key_file(path)
        except Exception:  # noqa: BLE001 - Format wird durch Ausprobieren erkannt
            continue
    raise MotionEyePiError(f"Private key file {path} is missing or unreadable.")


class MotionEyePiClient:
    """Schreibt über SSH auf den Pi."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        key_path: str,
        shutdown_command: str,
        timeout: float = 10.0,
    ) -> None:
        """Client für einen Pi anlegen."""
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.key_path = key_path
        self.shutdown_command = shutdown_command
        self.timeout = timeout

    def is_online(self) -> bool:
        """Steht der SSH-Port des Pi eine Verbindung zu?"""
        try:
            with socket.create_connection((self.host, self.port), 3):
                return True
        except OSError:
            return False

    def _connect(self) -> paramiko.SSHClient:
        """SSH-Verbindung zum Pi öffnen."""
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        kwargs = {
            "hostname": self.host,
            "port": self.port,
            "username": self.username,
            "timeout": self.timeout,
            "banner_timeout": self.timeout,
            "auth_timeout": self.timeout,
            "allow_agent": False,
            "look_for_keys": False,
        }
        if self.password:
            kwargs["password"] = self.password
        elif self.key_path:
            kwargs["pkey"] = _load_key(self.key_path)
        else:
            raise MotionEyePiError("No password and no private key file configured.")
        try:
            client.connect(**kwargs)
        except paramiko.AuthenticationException as err:
            raise MotionEyePiAuthError("The Pi rejected the SSH login.") from err
        except OSError as err:
            raise MotionEyePiError(f"Cannot reach the Pi at {self.host}: {err}") from err
        return client

    def get_info(self) -> dict:
        """Hostname, Modell, Kernel und MAC des Pi lesen."""
        client = self._connect()
        try:
            _, out, _ = client.exec_command(INFO_COMMAND, timeout=self.timeout)
            lines = out.read().decode().splitlines()
            if len(lines) < 4:
                raise MotionEyePiError("The Pi did not answer with hostname, model, kernel and MAC.")
            return {
                "hostname": lines[0].strip(),
                "model": lines[1].strip(),
                "kernel": lines[2].strip(),
                "mac": lines[3].strip(),
            }
        finally:
            client.close()

    def shutdown(self) -> None:
        """Den Pi herunterfahren.

        Der SSH-Kanal stirbt mit dem Shutdown; ein Abbruch der Verbindung nach
        dem Befehl gilt als Erfolg.
        """
        client = self._connect()
        try:
            _, out, _ = client.exec_command(self.shutdown_command, timeout=self.timeout)
            try:
                status = out.channel.recv_exit_status()
            except Exception:  # noqa: BLE001 - Verbindung endet mit dem Shutdown
                status = 0
            if status:
                raise MotionEyePiError(
                    f"The shutdown command exited with status {status}."
                )
        finally:
            client.close()

    def close(self) -> None:
        """Nichts zu tun; jede Verbindung wird nach dem Aufruf geschlossen."""
