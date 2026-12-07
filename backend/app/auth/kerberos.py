"""Kerberos GSSAPI authentication and Impala connection management."""

from __future__ import annotations

import logging
import os
import subprocess
from contextlib import contextmanager
from typing import Generator

from app.config import Settings

logger = logging.getLogger(__name__)


class KerberosAuthError(RuntimeError):
    """Raised when Kerberos ticket initialization or Impala GSSAPI handshake fails."""


def ensure_kerberos_ticket(settings: Settings) -> None:
    """Ensure a valid Kerberos TGT exists in the credential cache using the keytab."""
    if not settings.krb5_ktname or not settings.krb5_principal:
        logger.debug("KRB5_KTNAME or KRB5_PRINCIPAL not set; relying on ambient credential cache.")
        return

    os.environ["KRB5_KTNAME"] = settings.krb5_ktname

    # Check if an existing TGT is already valid
    klist_check = subprocess.run(["klist", "-s"], capture_output=True, check=False)
    if klist_check.returncode == 0:
        return

    logger.info("Refreshing Kerberos TGT for principal %s", settings.krb5_principal)
    kinit = subprocess.run(
        ["kinit", "-kt", settings.krb5_ktname, settings.krb5_principal],
        capture_output=True,
        text=True,
        check=False,
    )
    if kinit.returncode != 0:
        raise KerberosAuthError(f"kinit failed: {kinit.stderr.strip()}")


@contextmanager
def get_impala_connection(settings: Settings) -> Generator[object, None, None]:
    """Open a Kerberos GSSAPI-authenticated Impala connection and close it safely."""
    try:
        from impala.dbapi import connect
    except ImportError as exc:
        raise KerberosAuthError(
            "impyla is required for Impala connectivity. Install impyla and thrift-sasl."
        ) from exc

    ensure_kerberos_ticket(settings)

    conn = connect(
        host=settings.impala_host,
        port=settings.impala_port,
        use_ssl=settings.impala_use_ssl,
        auth_mechanism=settings.impala_auth_mechanism,
        kerberos_service_name=settings.impala_kerberos_service_name,
    )
    try:
        yield conn
    finally:
        conn.close()
